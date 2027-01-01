"""Checks narration against its script and times every word.

Runs on GitHub Actions (check-narration.yml) with the Whisper in tools/requirements.txt.

    python tools/narrator/check_words.py --pending
    python tools/narrator/check_words.py projects/clutch

Reads   PROJECT/voice/narration.json and the scene FLAC files beside it
Writes  PROJECT/voice/timings.json

Every paragraph is heard twice, by two different Whisper models, and compared word by word.
    fix     both models heard the same words differently from the script. A final video will not
            build until the paragraph is voiced again or listed in voice/accepted.csv.
    listen  only one model did, or it is a name, or the pace or a pause is odd. A person decides.
A paragraph that is voiced again is new audio, so it goes through both checks again by itself.
"""
import argparse
import csv
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

from script_text import NarrationError

MODEL = "small.en"  # first check, which also times the words
SECOND = "turbo"  # second check: a larger model, so the two rarely make the same mistake
CHECKS = 2  # raise this when the checks change, so a repeat run listens to everything again
PAUSE = 1.6  # seconds of silence inside a paragraph that sound like a fault
PACE = (1.5, 4.8)  # words a second that sound normal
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


def differences(expected, heard):
    """Every place the two lists of words differ: (first word, last word, script, heard)."""
    found = []
    for kind, a, b, c, d in difflib.SequenceMatcher(None, expected, heard, autojunk=False).get_opcodes():
        # "line up" and "lineup" sound the same
        if kind != "equal" and "".join(expected[a:b]) != "".join(heard[c:d]):
            found.append((a, b, " ".join(expected[a:b]), " ".join(heard[c:d])))
    return found


def known_names(project):
    """Words with their own pronunciation. Whisper often spells these its own way."""
    names = {}
    for path in (Path(__file__).with_name("pronunciation.csv"), project / "pronunciation.csv"):
        if path.exists():
            with path.open(encoding="utf-8", newline="") as file:
                for row in csv.DictReader(file):
                    names[row["word"]] = row["say"]
    return names


def compare(text, first, second, normalise, names):
    """Compares both hearings with the script. Returns (fix, listen) lists of (script, heard)."""
    for name, say in names.items():  # the respelling counts as the name
        pattern = re.compile(rf"\b{re.escape(say)}\b", re.IGNORECASE)
        first, second = pattern.sub(name, first), pattern.sub(name, second)
    expected = normalise(text).split()
    called = {word for name in names for word in normalise(name).split()}
    one, two = (differences(expected, normalise(said).split()) for said in (first, second))

    def meets(x, y):
        return x[0] <= y[1] and y[0] <= x[1]

    fix, listen = [], []
    for row in one:
        both = [other for other in two if meets(row, other)]
        named = bool(called & set(row[2].split()))
        (fix if both and not named else listen).append((row[2], row[3]))
    listen += [(row[2], row[3]) for row in two if not any(meets(row, other) for other in one)]
    return fix, listen


def odd_delivery(clip, words):
    """Long silences or a strange pace inside one paragraph."""
    notes = []
    block = RATE // 20
    loud = [abs(clip[i:i + block]).max() > 0.01 for i in range(0, max(1, len(clip) - block), block)]
    if any(loud):
        inside = loud[loud.index(True):len(loud) - loud[::-1].index(True)]
        longest = max((len(run) for run in "".join("x" if v else "." for v in inside).split("x")), default=0) / 20
        if longest > PAUSE:
            notes.append(f"a {longest:.1f} second pause")
        pace = words / max(0.1, len(inside) / 20)
        if words >= 8 and not PACE[0] <= pace <= PACE[1]:
            notes.append(f"{pace:.1f} words a second")
    else:
        notes.append("silence")
    return notes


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


def check_scene(scene, audio, transcribe, again, normalise, names):
    words, flagged = [], []
    for number, paragraph in enumerate(scene["paragraphs"], 1):
        begin, length, text = paragraph["start"], paragraph["duration"], paragraph["text"]
        clip = audio[int(begin * RATE):int((begin + length) * RATE)]
        heard = whole_words(transcribe(clip))
        first, second = " ".join(word["word"].strip() for word in heard), again(clip)
        fix, listen = compare(text, first, second, normalise, names)
        odd = odd_delivery(clip, len(text.split()))
        if fix or listen or odd:
            say = lambda rows: [f"“{a or 'nothing'}” heard as “{b or 'nothing'}”" for a, b in rows]
            flagged.append({"paragraph": f"{scene['scene']}.{number}", "level": "fix" if fix else "listen",
                            "fix": say(fix), "listen": say(listen) + odd, "script": text,
                            "heard": first, "heard_again": second})
        for word in time_script_words(text, heard, length):
            words.append({"word": word["word"], "start": round(begin + word["start"], 3),
                          "end": round(begin + min(word["end"], length), 3)})
    return words, flagged


def check(project):
    import whisper
    from whisper.normalizers import EnglishTextNormalizer

    narration = load(project / "voice/narration.json")
    earlier = load(project / "voice/timings.json") or {"scenes": [], "review": []}
    done = {scene["sha256"]: scene for scene in earlier["scenes"]} if earlier.get("checks") == CHECKS else {}
    names = known_names(project)
    model = second = None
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
            model, second = model or whisper.load_model(MODEL), second or whisper.load_model(SECOND)

            def transcribe(clip):
                result = model.transcribe(clip, language="en", word_timestamps=True, fp16=False,
                                          condition_on_previous_text=False)
                return [word for segment in result["segments"] for word in segment["words"]]

            def again(clip):
                return second.transcribe(clip, language="en", fp16=False,
                                         condition_on_previous_text=False)["text"].strip()

            words, flagged = check_scene(scene, whisper.load_audio(str(path)), transcribe, again,
                                         EnglishTextNormalizer(), names)
        scenes.append({"scene": scene["scene"], "file": scene["file"], "sha256": scene["sha256"],
                       "start": scene["start"], "duration": scene["duration"],
                       "words": [{k: float(v) if k != "word" else v for k, v in w.items()} for w in words]})
        review += flagged
    (project / "voice/timings.json").write_text(json.dumps(
        {"duration": narration["duration"], "checks": CHECKS, "review": review, "scenes": scenes},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    count = sum(len(scene["words"]) for scene in scenes)
    print(f"### {project.name}\n\n{count} words timed in {len(scenes)} scenes.\n")
    for level, title in (("fix", "Voice these again. Both checks heard something else"),
                         ("listen", "Listen to these. One check was unsure")):
        rows = [row for row in review if row["level"] == level]
        if rows:
            print(f"**{title}:**\n")
            for row in rows:
                print(f"- **{row['paragraph']}**: " + "; ".join(row["fix"] + row["listen"]) + f"\n  - Script: {row['script']}")
            print()
    if not review:
        print("Both checks heard every word of the script.")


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
