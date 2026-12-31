"""Voices a video script through VoiceStudio.

Run on the computer where VoiceStudio is open. Needs only Python 3.9 or newer.

    python3 tools/narrator/narrate.py --check
    python3 tools/narrator/narrate.py projects/clutch
    python3 tools/narrator/narrate.py projects/clutch --retake 02-friction.1

Reads   PROJECT/script.md, PROJECT/pronunciation.csv (optional)
Writes  PROJECT/voice/<scene>.flac and PROJECT/voice/narration.json

Finished paragraphs are cached, so editing one paragraph re-voices only that one, and
moving a scene to another project re-voices nothing.
Commit and push the voice folder afterwards. GitHub then checks the words and works
out their timings (see check_words.py).
"""
import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

from script_text import HERE, NarrationError, pronounce, read_pronunciations, read_script

URL = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")

# Engines whose model weights are licensed for non-commercial use only.
NON_COMMERCIAL_ENGINES = {"omnivoice", "omnivoice-mlx", "omnivoice-gguf"}


TIMEOUT = 300  # seconds; one paragraph normally takes under a minute
ATTEMPTS = 3


def call(path, body=None):
    """Asks VoiceStudio, trying again if it is busy or stuck."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return ask(path, body)
        except Busy as problem:
            if attempt == ATTEMPTS:
                raise NarrationError(f"{problem} Quit and reopen VoiceStudio, then run this again. "
                                     "It carries on from where it stopped.") from problem
            print(f"    {problem} Trying again ({attempt + 1} of {ATTEMPTS})...", flush=True)
            time.sleep(10)


class Busy(Exception):
    pass


def ask(path, body):
    request = urllib.request.Request(URL + path, data=body)
    if body is not None:
        request.add_header("Content-Type", "application/json")
    key = os.environ.get("OMNIVOICE_API_KEY")
    if key:
        request.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        if error.code in (429, 503):
            raise Busy(f"VoiceStudio is busy: {detail}") from error
        raise NarrationError(f"VoiceStudio refused {path}: {detail}") from error
    except socket.timeout as error:
        raise Busy(f"VoiceStudio did not answer within {TIMEOUT // 60} minutes.") from error
    except OSError as error:
        raise NarrationError(f"Cannot reach VoiceStudio at {URL}. Is the app open?") from error


def check_setup(voice):
    if voice["monetised"] and voice["engine"] in NON_COMMERCIAL_ENGINES:
        raise NarrationError(f"The channel is monetised, but '{voice['engine']}' is licensed for "
                             "non-commercial use only. Switch the engine in voice.json, "
                             "for example to voxcpm2.")
    engines = {row["id"]: row for row in json.loads(call("/engines/tts"))["backends"]}
    engine = engines.get(voice["engine"], {})
    if not engine.get("available"):
        reason = engine.get("reason") or "VoiceStudio does not list it."
        raise NarrationError(f"Voice engine '{voice['engine']}' is not ready. {reason}")
    voices = json.loads(call("/v1/audio/voices"))["voices"]
    match = [row for row in voices if row.get("voice_id") == voice["profile_id"]]
    if not match:
        raise NarrationError(f"Voice '{voice['profile_name']}' ({voice['profile_id']}) is not in "
                             "VoiceStudio. Update tools/narrator/voice.json.")
    print(f"Voice: {match[0].get('name')}   Engine: {voice['engine']}")


def voice_paragraph(spoken, seed, voice, cache):
    """Returns (file, whether it was voiced just now)."""
    recipe = [spoken, seed] + [voice[k] for k in ("engine", "profile_id", "language", "speed", "steps")]
    path = cache / (hashlib.sha256(json.dumps(recipe).encode()).hexdigest()[:16] + ".wav")
    if path.exists():
        return path, False
    for twin in sorted(cache.parents[2].glob(f"*/voice/parts/{path.name}")):  # a scene moved between videos
        shutil.copy(twin, path)
        return path, False
    audio = call("/v1/audio/speech", json.dumps({
        "model": voice["engine"],
        "input": spoken,
        "voice": voice["profile_id"],
        "language": voice["language"],
        "speed": voice["speed"],
        "seed": seed,
        "num_step": voice["steps"],
        "response_format": "wav",
    }).encode())
    partial = path.with_suffix(".partial")
    partial.write_bytes(audio)
    partial.replace(path)
    time.sleep(voice["rest_seconds"])  # lets the computer cool between paragraphs
    return path, True


def join(paths, gap, output):
    """Joins the takes with silence between them. Returns each take's (start, duration)."""
    spans, position = [], 0
    with wave.open(str(output), "wb") as target:
        layout = None
        for path in paths:
            with wave.open(str(path)) as source:
                if layout is None:
                    layout = source.getparams()[:3]
                    target.setnchannels(layout[0])
                    target.setsampwidth(layout[1])
                    target.setframerate(layout[2])
                elif source.getparams()[:3] != layout:
                    raise NarrationError(f"{path.name} has a different audio format from the rest.")
                if spans:
                    frames = int(gap * layout[2])
                    target.writeframes(b"\0" * (frames * layout[0] * layout[1]))
                    position += frames
                target.writeframes(source.readframes(source.getnframes()))
                spans.append((round(position / layout[2], 3), round(source.getnframes() / layout[2], 3)))
                position += source.getnframes()
    return spans


def compress(source, output):
    """Writes a lossless FLAC with the converter built into macOS, or FFmpeg elsewhere."""
    if shutil.which("afconvert"):
        command = ["afconvert", "-f", "flac", "-d", "flac", str(source), str(output)]
    elif shutil.which("ffmpeg"):
        command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), str(output)]
    else:
        raise NarrationError("Install FFmpeg to save the narration.")
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode or not output.exists():
        raise NarrationError(f"Could not save {output.name}: {result.stderr.strip()[:300]}")


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def choose_seeds(scenes, entries, earlier, retakes, voice):
    """Keeps the seed each paragraph was last voiced with. A retake moves to the next one."""
    kept = {paragraph["spoken"]: paragraph["seed"]
            for scene in earlier for paragraph in scene["paragraphs"]}
    seeds, known = {}, set()
    for name, paragraphs in scenes:
        for number, text in enumerate(paragraphs, 1):
            label = f"{name}.{number}"
            known.add(label)
            seeds[label] = kept.get(pronounce(text, entries), voice["seed"]) + (label in retakes)
    unknown = sorted(set(retakes) - known)
    if unknown:
        raise NarrationError("No such paragraph: " + ", ".join(unknown) +
                             ". Write the scene and paragraph number, for example 01-hook.2")
    return seeds


def narrate(project, voice, retakes):
    scenes = read_script(project / "script.md")
    entries = read_pronunciations(project)
    output = project / "voice"
    manifest = output / "narration.json"
    earlier = json.loads(manifest.read_text(encoding="utf-8"))["scenes"] if manifest.exists() else []
    seeds = choose_seeds(scenes, entries, earlier, retakes, voice)
    saved = {scene["take"]: scene["sha256"] for scene in earlier}
    cache = output / "parts"
    cache.mkdir(parents=True, exist_ok=True)
    rows, total = [], 0.0
    count, done = sum(len(paragraphs) for _, paragraphs in scenes), 0
    print(f"{count} paragraphs. The first one can take a minute while the voice loads.", flush=True)
    for name, paragraphs in scenes:
        files, voiced = [], 0
        for number, text in enumerate(paragraphs, 1):
            path, is_new = voice_paragraph(pronounce(text, entries), seeds[f"{name}.{number}"], voice, cache)
            files.append(path)
            voiced += is_new
            done += 1
            print(f"  [{done}/{count}] {name}.{number} {'voiced' if is_new else 'kept'}", flush=True)
        joined, path = cache / f"{name}.joined", output / f"{name}.flac"
        spans = join(files, voice["paragraph_gap"], joined)
        take = file_hash(joined)
        if not path.exists() or saved.get(take) != file_hash(path):  # leave unchanged scenes alone
            compress(joined, path)
        joined.unlink()
        length = round(sum(spans[-1]), 3)
        rows.append({
            "scene": name, "file": path.name, "start": round(total, 3), "duration": length,
            "sha256": file_hash(path), "take": take,
            "paragraphs": [{"text": text, "spoken": pronounce(text, entries),
                            "seed": seeds[f"{name}.{number}"], "start": start, "duration": duration}
                           for number, (text, (start, duration)) in enumerate(zip(paragraphs, spans), 1)],
        })
        total += length + voice["scene_gap"]
        print(f"  {name}: {length:.1f}s, {voiced} of {len(paragraphs)} paragraphs voiced", flush=True)
    total -= voice["scene_gap"]
    manifest.write_text(json.dumps({
        "voice": voice["profile_name"], "engine": voice["engine"],
        "duration": round(total, 3), "scenes": rows,
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Narration: {int(total // 60)}:{int(total % 60):02d} in {output}")
    names = {row["file"] for row in rows}
    stale = sorted(path.name for path in output.glob("*.flac") if path.name not in names)
    if stale:
        print("Not in the script any more, safe to delete: " + ", ".join(stale))
    print("Next: listen to it, then commit and push the voice folder.")


def main():
    parser = argparse.ArgumentParser(description="Voice a script through VoiceStudio.")
    parser.add_argument("project", nargs="?", type=Path)
    parser.add_argument("--check", action="store_true", help="check the setup and stop")
    parser.add_argument("--retake", action="append", default=[], metavar="SCENE.NUMBER",
                        help="voice this paragraph differently, for example 01-hook.2")
    options = parser.parse_args()
    if not options.check and not options.project:
        parser.error("give a project folder, for example projects/clutch")
    voice = json.loads((HERE / "voice.json").read_text(encoding="utf-8"))
    check_setup(voice)
    if not options.check:
        narrate(options.project, voice, options.retake)


if __name__ == "__main__":
    try:
        main()
    except NarrationError as error:
        sys.exit(f"Error: {error}")
