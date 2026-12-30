"""Turns a video script into narration through VoiceStudio.

Run on the computer where VoiceStudio is open. Needs only Python 3.9 or newer.

    python3 tools/narrator/narrate.py --check
    python3 tools/narrator/narrate.py projects/clutch

Reads   PROJECT/script.md, PROJECT/pronunciation.csv (optional)
Writes  PROJECT/voice/<scene>.wav and PROJECT/voice/timings.json

Finished paragraphs are cached, so editing one paragraph re-voices only that one.
"""
import argparse
import csv
import difflib
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")

# Engines whose model weights are licensed for non-commercial use only.
NON_COMMERCIAL_ENGINES = {"omnivoice", "omnivoice-mlx", "omnivoice-gguf"}

SCENE = re.compile(r"^##\s+([a-z0-9][a-z0-9-]*)\s*$")
WORD = re.compile(r"[^\W_]+(?:[.,'’:/-][^\W_]+)*")


class NarrationError(Exception):
    pass


# --- VoiceStudio -----------------------------------------------------------

def call(path, body=None, content_type="application/json"):
    request = urllib.request.Request(URL + path, data=body)
    if body is not None:
        request.add_header("Content-Type", content_type)
    key = os.environ.get("OMNIVOICE_API_KEY")
    if key:
        request.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(request, timeout=1800) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        raise NarrationError(f"VoiceStudio refused {path}: {detail}") from error
    except OSError as error:
        raise NarrationError(f"Cannot reach VoiceStudio at {URL}. Is the app open?") from error


def speak(text, voice, engine, seed):
    return call("/v1/audio/speech", json.dumps({
        "model": engine,
        "input": text,
        "voice": voice["profile_id"],
        "language": voice["language"],
        "speed": voice["speed"],
        "seed": seed,
        "num_step": voice["steps"],
        "response_format": "wav",
    }).encode())


def transcribe(audio):
    mark = uuid.uuid4().hex
    fields = {"model": "whisper-1", "language": "en", "response_format": "verbose_json",
              "timestamp_granularities[]": "word"}
    parts = [f'--{mark}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
             for name, value in fields.items()]
    parts.append(f'--{mark}\r\nContent-Disposition: form-data; name="file"; '
                 f'filename="take.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
    body = b"".join(parts) + audio + f"\r\n--{mark}--\r\n".encode()
    return json.loads(call("/v1/audio/transcriptions", body, f"multipart/form-data; boundary={mark}"))


def listen(path):
    """Transcribes a file and returns its words with start and end times."""
    words = transcribe(path.read_bytes()).get("words")
    if not words:
        raise NarrationError("VoiceStudio returned no word timings. Choose a Whisper engine "
                             "under Settings > Models > speech recognition.")
    return words


def check_setup(voice, engine):
    engines = json.loads(call("/engines/tts"))
    rows = {row["id"]: row for row in engines["backends"]}
    if not rows.get(engine, {}).get("available"):
        reason = rows.get(engine, {}).get("reason") or "VoiceStudio does not list it."
        raise NarrationError(f"Voice engine '{engine}' is not ready. {reason}")
    voices = json.loads(call("/v1/audio/voices"))
    rows = voices.get("voices") or voices.get("data") or []
    match = [row for row in rows if row.get("voice_id") == voice["profile_id"]]
    if not match:
        raise NarrationError(f"Voice '{voice['profile_name']}' ({voice['profile_id']}) is not in "
                             "VoiceStudio. Update tools/narrator/voice.json.")
    try:
        transcribe(silence())
    except NarrationError as error:
        raise NarrationError("The voice is ready, but VoiceStudio cannot check the words yet. "
                             "Install a speech-to-text model in its Model Catalogue. "
                             f"Details: {error}") from error
    print(f"Voice: {match[0].get('name')}   Engine: {engine}   Word check: ready")


# --- Script ----------------------------------------------------------------

def read_script(path):
    """Returns [(scene id, [paragraph, ...])]. Lines starting with > are visual notes."""
    scenes, seen = [], set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        heading = SCENE.match(line)
        if heading:
            if heading[1] in seen:
                raise NarrationError(f"{path}:{number}: scene '{heading[1]}' appears twice.")
            seen.add(heading[1])
            scenes.append((heading[1], [""]))
        elif line.startswith("##"):
            raise NarrationError(f"{path}:{number}: name scenes like '## 01-hook' "
                                 "(lowercase letters, numbers and hyphens).")
        elif scenes and not line.startswith((">", "#")):
            if line.strip():
                scenes[-1][1][-1] = f"{scenes[-1][1][-1]} {line.strip()}".strip()
            elif scenes[-1][1][-1]:
                scenes[-1][1].append("")
    scenes = [(name, [p for p in paragraphs if p]) for name, paragraphs in scenes]
    if not scenes:
        raise NarrationError(f"{path} has no scenes. Start each one with '## 01-hook'.")
    for name, paragraphs in scenes:
        if not paragraphs:
            raise NarrationError(f"Scene '{name}' has no narration.")
    return scenes


def read_pronunciations(project):
    entries = {}
    for path in (HERE / "pronunciation.csv", project / "pronunciation.csv"):
        if path.exists():
            with path.open(encoding="utf-8", newline="") as file:
                for row in csv.DictReader(file):
                    if row.get("word") and row.get("say"):
                        entries[row["word"].strip()] = row["say"].strip()
    return entries


def pronounce(text, entries):
    if not entries:
        return text
    longest_first = sorted(entries, key=len, reverse=True)
    pattern = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, longest_first)) + r")(?!\w)")
    return pattern.sub(lambda match: entries[match[1]], text)


# --- Checking and timing ---------------------------------------------------

def plain(text):
    return [re.sub(r"[^\w]", "", word).lower() for word in WORD.findall(text)]


def word_error(expected, heard):
    """Share of expected words that were changed, dropped or added."""
    previous = list(range(len(heard) + 1))
    for i, a in enumerate(expected, 1):
        row = [i]
        for j, b in enumerate(heard, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j - 1] + (a != b)))
        previous = row
    return previous[-1] / max(1, len(expected))


def caption_words(text, heard, duration):
    """Puts the heard timings onto the script's own words, so captions keep its spelling."""
    shown = [word for word in text.split() if plain(word)]
    heard = [word for word in heard if plain(word["word"])]
    keys = ["".join(plain(word)) for word in shown]
    heard_keys = ["".join(plain(word["word"])) for word in heard]
    times = [None] * len(shown)
    for a, b, size in difflib.SequenceMatcher(None, keys, heard_keys, autojunk=False).get_matching_blocks():
        for k in range(size):
            times[a + k] = (heard[b + k]["start"], heard[b + k]["end"])
    index = 0
    while index < len(times):  # spread unmatched words over the gap between matched ones
        if times[index] is None:
            stop = index
            while stop < len(times) and times[stop] is None:
                stop += 1
            begin = times[index - 1][1] if index else 0.0
            finish = max(begin, times[stop][0] if stop < len(times) else duration)
            step = (finish - begin) / (stop - index)
            for k in range(index, stop):
                times[k] = (begin + step * (k - index), begin + step * (k - index + 1))
            index = stop
        index += 1
    return [{"word": word, "start": round(start, 3), "end": round(end, 3)}
            for word, (start, end) in zip(shown, times)]


# --- Audio -----------------------------------------------------------------

def silence():
    """One quiet second, used to test speech recognition before voicing anything."""
    file = io.BytesIO()
    with wave.open(file, "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(16000)
        target.writeframes(b"\0" * 32000)
    return file.getvalue()


def audio_info(path):
    with wave.open(str(path)) as file:
        return file.getparams()[:3], file.getnframes() / file.getframerate()


def join(paths, gap, output):
    with wave.open(str(output), "wb") as target:
        layout = None
        for index, path in enumerate(paths):
            with wave.open(str(path)) as source:
                if layout is None:
                    layout = source.getparams()[:3]
                    target.setnchannels(layout[0])
                    target.setsampwidth(layout[1])
                    target.setframerate(layout[2])
                elif source.getparams()[:3] != layout:
                    raise NarrationError(f"{path.name} has a different audio format. Use --force.")
                if index:
                    target.writeframes(b"\0" * (int(gap * layout[2]) * layout[0] * layout[1]))
                target.writeframes(source.readframes(source.getnframes()))


# --- Narration -------------------------------------------------------------

def voice_paragraph(text, spoken, voice, engine, cache, force):
    """Returns the cached take for this text, or makes up to `takes` and keeps the best."""
    recipe = [spoken, engine] + [voice[k] for k in ("profile_id", "language", "speed", "seed", "steps")]
    key = hashlib.sha256(json.dumps(recipe).encode()).hexdigest()[:16]
    audio, notes = cache / f"{key}.wav", cache / f"{key}.json"
    if audio.exists() and notes.exists() and not force:
        return audio, json.loads(notes.read_text(encoding="utf-8")), False
    best = None
    trial = cache / f"{key}.trial.wav"
    for take in range(voice["takes"]):
        time.sleep(voice["rest_seconds"])  # lets the computer cool between takes
        seed = voice["seed"] + take
        trial.write_bytes(speak(spoken, voice, engine, seed))
        heard = listen(trial)
        said = plain(" ".join(word["word"] for word in heard))
        # A respelled word is usually heard back in its normal spelling, so accept either.
        error = min(word_error(plain(wanted), said) for wanted in (spoken, text))
        if best is None or error < best["error"]:
            best = {"error": round(error, 3), "seed": seed, "words": heard}
            trial.replace(audio)
        if best["error"] <= voice["max_word_error"]:
            break
    trial.unlink(missing_ok=True)
    notes.write_text(json.dumps(best), encoding="utf-8")
    return audio, best, True


def narrate(project, voice, engine, force):
    scenes = read_script(project / "script.md")
    entries = read_pronunciations(project)
    output = project / "voice"
    cache = output / "parts"
    cache.mkdir(parents=True, exist_ok=True)
    timeline, clock, review = [], 0.0, []
    for name, paragraphs in scenes:
        files, words, offset, fresh = [], [], 0.0, 0
        for text in paragraphs:
            audio, take, is_new = voice_paragraph(
                text, pronounce(text, entries), voice, engine, cache, force)
            duration = audio_info(audio)[1]
            for word in caption_words(text, take["words"], duration):
                words.append({"word": word["word"], "start": round(word["start"] + offset, 3),
                              "end": round(word["end"] + offset, 3)})
            if take["error"] > voice["max_word_error"]:
                review.append(f"{name}: {take['error']:.0%} of words differ in \"{text[:60]}\"")
            files.append(audio)
            fresh += is_new
            offset += duration + voice["paragraph_gap"]
        path = output / f"{name}.wav"
        join(files, voice["paragraph_gap"], path)
        length = audio_info(path)[1]
        timeline.append({"scene": name, "file": path.name, "start": round(clock, 3),
                         "duration": round(length, 3), "words": words})
        clock += length + voice["scene_gap"]
        print(f"  {name}: {length:.1f}s, {fresh} of {len(paragraphs)} paragraphs voiced", flush=True)
    names = {f"{name}.wav" for name, _ in scenes}
    stale = sorted(path.name for path in output.glob("*.wav") if path.name not in names)
    total = clock - voice["scene_gap"]
    (output / "timings.json").write_text(json.dumps({
        "voice": voice["profile_name"], "engine": engine,
        "duration": round(total, 3), "scenes": timeline, "review": review,
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Narration: {int(total // 60)}:{int(total % 60):02d} in {output}")
    if stale:
        print("Not in the script any more, safe to delete: " + ", ".join(stale))
    if review:
        print("Listen to these before going on:")
        for line in review:
            print("  " + line)


def main():
    parser = argparse.ArgumentParser(description="Voice a script through VoiceStudio.")
    parser.add_argument("project", nargs="?", type=Path)
    parser.add_argument("--check", action="store_true", help="check the setup and stop")
    parser.add_argument("--force", action="store_true", help="voice every paragraph again")
    options = parser.parse_args()
    voice = json.loads((HERE / "voice.json").read_text(encoding="utf-8"))
    engine = voice["engine"]
    if voice["monetised"] and engine in NON_COMMERCIAL_ENGINES:
        raise NarrationError(f"The channel is monetised, but '{engine}' is licensed for "
                             "non-commercial use only. Switch the engine in voice.json, "
                             "for example to voxcpm2.")
    check_setup(voice, engine)
    if options.check:
        return
    if not options.project:
        parser.error("give a project folder, for example projects/clutch")
    narrate(options.project, voice, engine, options.force)


if __name__ == "__main__":
    try:
        main()
    except NarrationError as error:
        sys.exit(f"Error: {error}")
