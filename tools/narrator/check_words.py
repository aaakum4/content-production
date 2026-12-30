"""Checks narration against its script and times every word.

Runs on GitHub Actions (check-narration.yml) with the Whisper in tools/requirements.txt.

    python tools/narrator/check_words.py --pending
    python tools/narrator/check_words.py projects/clutch

Reads   PROJECT/voice/narration.json and the scene FLAC files beside it
Writes  PROJECT/voice/timings.json
"""
import argparse
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

from script_text import NarrationError

MODEL = "small.en"
MAX_WORD_ERROR = 0.1  # share of words that may differ before a paragraph is flagged
RATE = 16000  # samples per second that Whisper works in


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def is_pending(project):
    """True if the narration changed since its words were last timed."""
    narration, timings = load(project / "voice/narration.json"), load(project / "voice/timings.json")
    if not narration:
        return False
    wanted = [(s["scene"], s["sha256"], s["start"]) for s in narration["scenes"]]
    return not timings or wanted != [(s["scene"], s["sha256"], s["start"]) for s in timings["scenes"]]


def word_error(expected, heard):
    """Share of expected words that were changed, dropped or added."""
    previous = list(range(len(heard) + 1))
    for i, a in enumerate(expected, 1):
        row = [i]
        for j, b in enumerate(heard, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j - 1] + (a != b)))
        previous = row
    return previous[-1] / max(1, len(expected))


def bare(word):
    return re.sub(r"[^\w]", "", word).lower()


def time_script_words(text, heard, duration):
    """Puts the heard timings onto the script's own words, so captions keep its spelling."""
    shown = [word for word in text.split() if bare(word)]
    heard = [word for word in heard if bare(word["word"])]
    times = [None] * len(shown)
    matcher = difflib.SequenceMatcher(None, [bare(w) for w in shown],
                                      [bare(w["word"]) for w in heard], autojunk=False)
    for a, b, size in matcher.get_matching_blocks():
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
    return [{"word": word, "start": start, "end": end} for word, (start, end) in zip(shown, times)]


def whole_words(pieces):
    """Rejoins words that Whisper splits, such as " 3" and ",000"."""
    words = []
    for piece in pieces:
        if words and not piece["word"].startswith(" "):
            words[-1] = {**words[-1], "word": words[-1]["word"] + piece["word"], "end": piece["end"]}
        else:
            words.append(piece)
    return words


def check_scene(scene, audio, transcribe, normalise):
    words, flagged = [], []
    for number, paragraph in enumerate(scene["paragraphs"], 1):
        begin, length = paragraph["start"], paragraph["duration"]
        clip = audio[int(begin * RATE):int((begin + length) * RATE)]
        heard = whole_words(transcribe(clip))
        said = " ".join(word["word"].strip() for word in heard)
        # A respelled word is usually heard back in its normal spelling, so accept either.
        error = min(word_error(normalise(wanted).split(), normalise(said).split())
                    for wanted in (paragraph["text"], paragraph["spoken"]))
        if error > MAX_WORD_ERROR:
            flagged.append({"paragraph": f"{scene['scene']}.{number}", "difference": round(error, 2),
                            "script": paragraph["text"], "heard": said})
        for word in time_script_words(paragraph["text"], heard, length):
            words.append({"word": word["word"], "start": round(begin + word["start"], 3),
                          "end": round(begin + min(word["end"], length), 3)})
    return words, flagged


def check(project):
    import whisper
    from whisper.normalizers import EnglishTextNormalizer

    narration = load(project / "voice/narration.json")
    earlier = load(project / "voice/timings.json") or {"scenes": [], "review": []}
    done = {scene["sha256"]: scene for scene in earlier["scenes"]}
    model = None
    scenes, review = [], []
    for scene in narration["scenes"]:
        kept = done.get(scene["sha256"])
        if kept and kept["scene"] == scene["scene"]:
            words = kept["words"]
            flagged = [row for row in earlier["review"]
                       if row["paragraph"].rsplit(".", 1)[0] == scene["scene"]]
        else:
            path = project / "voice" / scene["file"]
            if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != scene["sha256"]:
                raise NarrationError(f"{scene['file']} is missing or does not match narration.json. "
                                     "Commit the whole voice folder together.")
            model = model or whisper.load_model(MODEL)

            def transcribe(clip):
                result = model.transcribe(clip, language="en", word_timestamps=True, fp16=False,
                                          condition_on_previous_text=False)
                return [word for segment in result["segments"] for word in segment["words"]]

            words, flagged = check_scene(scene, whisper.load_audio(str(path)), transcribe,
                                         EnglishTextNormalizer())
        scenes.append({"scene": scene["scene"], "file": scene["file"], "sha256": scene["sha256"],
                       "start": scene["start"], "duration": scene["duration"],
                       "words": [{k: float(v) if k != "word" else v for k, v in w.items()} for w in words]})
        review += flagged
    (project / "voice/timings.json").write_text(json.dumps(
        {"duration": narration["duration"], "review": review, "scenes": scenes},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    count = sum(len(scene["words"]) for scene in scenes)
    print(f"### {project.name}\n\n{count} words timed in {len(scenes)} scenes.\n")
    if review:
        print("Listen to these paragraphs. They may be misread:\n")
        for row in review:
            print(f"- **{row['paragraph']}**\n  - Script: {row['script']}\n  - Heard: {row['heard']}")
    else:
        print("Every paragraph matches the script.")


def main():
    parser = argparse.ArgumentParser(description="Check narration and time its words.")
    parser.add_argument("project", nargs="?", type=Path)
    parser.add_argument("--pending", action="store_true",
                        help="list the projects whose narration still needs checking")
    options = parser.parse_args()
    if options.pending:
        for path in sorted(Path("projects").glob("*/voice/narration.json")):
            if is_pending(path.parents[1]):
                print(path.parents[1].name)
    elif options.project:
        check(options.project)
    else:
        parser.error("give a project folder, for example projects/clutch")


if __name__ == "__main__":
    try:
        main()
    except NarrationError as error:
        sys.exit(f"Error: {error}")
