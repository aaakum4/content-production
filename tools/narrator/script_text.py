"""Reads video scripts and pronunciation lists. Standard library only."""
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENE = re.compile(r"^##\s+([a-z0-9][a-z0-9-]*)\s*$")


class NarrationError(Exception):
    pass


def read_script(path):
    """Returns [(scene id, [paragraph, ...])]. Lines starting with > are visual notes."""
    if not path.exists():
        raise NarrationError(f"{path} does not exist.")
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
