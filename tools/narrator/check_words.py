"""Checks narration against its script and times every word.

Runs on GitHub Actions (check-narration.yml) with the Whisper in tools/requirements.txt.

    python tools/narrator/check_words.py --pending
    python tools/narrator/check_words.py projects/clutch
    python tools/narrator/check_words.py --settle projects/clutch     only the third hearing, for words still marked fix

Reads   PROJECT/voice/narration.json and the scene FLAC files beside it
Writes  PROJECT/voice/timings.json

Every paragraph is heard twice, by two different Whisper models, and compared word by word.
    fix     both models heard the same words differently from the script. A final video will not
            build until the paragraph is voiced again or listed in voice/accepted.csv.
    listen  only one model did, or it is a name, or the pace or a pause is odd. A person decides.
Words that sound the same but are written differently ("a hundred" and "100", "brakes" and "breaks")
are not mistakes. Whatever both models still hear wrongly goes to a third, the largest one. If that one
hears the script's words, the paragraph drops to listen.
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
THIRD = "large-v3"  # third check, only for words that both others heard wrongly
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


# The same sounds, spelled two ways. Only true sound-alikes belong here.
SAME = {"a hundred": "one hundred", "a thousand": "one thousand", "a million": "one million", "nought": "zero", "per cent": "percent",
        "adviser": "advisor", "breaks": "brakes", "break": "brake", "breaking": "braking", "matt": "mat", "alright": "all right",
        "secondhand": "second hand", "second-hand": "second hand", "mm": "millimetres", "km/h": "kilometres an hour", "km": "kilometres"}


def spoken(text, normalise):
    """The words of a text, without differences that cannot be heard."""
    text = re.sub(r"[$£€¥]", "", text.lower()).replace("%", " percent")
    text = re.sub(r"(?<=\d)(?=mm|km)", " ", text)
    text = re.sub(r"\b(?!(?:he|she|it|that|there|here|what|who|where|how|let)\b)(\w+)(?:'s|’s|s'|s’)(?!\w)", r"\1s", text)  # sport's, sports and sports' sound the same
    for one, other in SAME.items():
        text = re.sub(rf"(?<!\w){re.escape(one)}(?!\w)", other, text)
    # A sentence at a time, or "Three hundred. Three fifty." becomes one number.
    words = [word for part in re.split(r"(?<=[.?!])\s+", text) for word in re.sub(r"[$£€¥]", "", normalise(part)).split()]
    # "ten to twenty thousand" is often written 10,000 to 20,000
    return [re.sub(r"000$", "", word) if words[i + 1:i + 2] == ["to"] and re.fullmatch(r"\d+000", "".join(words[i + 2:i + 3])) else word
            for i, word in enumerate(words)]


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
    expected = spoken(text, normalise)
    called = {word for name in names for word in normalise(name).split()}
    called |= {word + "s" for word in called}  # Lauda's
    one, two = (differences(expected, spoken(said, normalise)) for said in (first, second))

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


def settle(project):
    """Looks again at every paragraph marked fix. Returns how many are still wrong."""
    import whisper
    from whisper.normalizers import EnglishTextNormalizer

    path, names, normalise = project / "voice/timings.json", known_names(project), EnglishTextNormalizer()
    timings, narration = load(path), load(project / "voice/narration.json")
    model, left = None, 0
    for row in timings["review"]:
        if row["level"] != "fix":
            continue
        say = lambda rows: [f"“{a or 'nothing'}” heard as “{b or 'nothing'}”" for a, b in rows]
        odd = [note for note in row["listen"] if "heard as" not in note]
        fix, listen = compare(row["script"], row["heard"], row["heard_again"], normalise, names)
        if fix:
            name, number = row["paragraph"].rsplit(".", 1)
            scene = next(scene for scene in narration["scenes"] if scene["scene"] == name)
            part = scene["paragraphs"][int(number) - 1]
            audio = whisper.load_audio(str(project / "voice" / scene["file"]))
            clip = audio[int(part["start"] * RATE):int((part["start"] + part["duration"]) * RATE)]
            model = model or whisper.load_model(THIRD)
            row["heard_third"] = model.transcribe(clip, language="en", fp16=False, condition_on_previous_text=False)["text"].strip()
            wrong, _ = compare(row["script"], row["heard_third"], row["heard_third"], normalise, names)
            heard_wrong = {word for pair in wrong for word in pair[0].split()} | {pair[1] for pair in wrong if not pair[0]}
            still = [pair for pair in fix if set(pair[0].split()) & heard_wrong or (not pair[0] and pair[1] in heard_wrong)]
            listen += [pair for pair in fix if pair not in still]
            fix = still
        row["fix"], row["listen"], row["level"] = say(fix), say(listen) + odd, "fix" if fix else "listen"
        left += bool(fix)
        print(f"- {project.name} {row['paragraph']}: {row['level']} {row['fix']}\n  - Script: {row['script']}\n  - Third: {row.get('heard_third', '(only spelled differently)')}", flush=True)
    timings["review"] = [row for row in timings["review"] if row["fix"] or row["listen"]]
    path.write_text(json.dumps(timings, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return left


def check(project, afresh=False):
    import whisper
    from whisper.normalizers import EnglishTextNormalizer

    narration = load(project / "voice/narration.json")
    earlier = load(project / "voice/timings.json") or {"scenes": [], "review": []}
    done = {scene["sha256"]: scene for scene in earlier["scenes"]} if earlier.get("checks") == CHECKS and not afresh else {}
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
    if any(row["level"] == "fix" for row in review):
        model = second = None  # the third model is large, so make room for it
        settle(project)
        review = load(project / "voice/timings.json")["review"]
    count = sum(len(scene["words"]) for scene in scenes)
    print(f"### {project.name}\n\n{count} words timed in {len(scenes)} scenes.\n")
    for level, title in (("fix", "Voice these again. All three checks heard something else"),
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
    parser.add_argument("--afresh", action="store_true", help="hear every scene again, even unchanged ones")
    parser.add_argument("--settle", action="store_true", help="only hear paragraphs marked fix a third time")
    options = parser.parse_args()
    if options.pending:
        for path in sorted(Path("projects").glob("*/voice/narration.json")):
            if is_pending(path.parents[1]):
                print(path.parents[1].name)
    elif options.project and options.settle:
        settle(options.project)
    elif options.project:
        check(options.project, options.afresh)
    else:
        parser.error("give a project folder, for example projects/clutch")


if __name__ == "__main__":
    try:
        main()
    except NarrationError as error:
        sys.exit(f"Error: {error}")
