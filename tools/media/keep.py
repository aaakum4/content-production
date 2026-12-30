"""Moves the good finds into the catalogue and throws the rest away.

    python3 tools/media/keep.py aero 1-3 7      keep these numbers from the aero preview sheet
    python3 tools/media/keep.py fibres          keep none

The catalogue is assets/library/catalogue.csv, with a preview sheet per topic in assets/library/sheets.
Needs Pillow.
"""
import csv
import sys

from PIL import Image

from find import COLUMNS, LIBRARY, sheet


def numbers(words):
    for word in words:
        first, _, last = word.partition("-")
        yield from range(int(first), int(last or first) + 1)


def main():
    topic, wanted = sys.argv[1], sorted(set(numbers(sys.argv[2:])))
    found, catalogue = LIBRARY / "found", LIBRARY / "catalogue.csv"
    rows = list(csv.DictReader((found / f"{topic}.csv").open(encoding="utf-8", newline="")))
    page, kept = Image.open(found / f"{topic}.jpg"), []
    for number in wanted:
        x, y = (number - 1) % 6 * 250, (number - 1) // 6 * 190
        image = page.crop((x + 4, y + 22, x + 246, y + 186))
        kept.append({**rows[number - 1], "id": f"{topic}-{len(kept) + 1:02d}", "image": image})
    old = list(csv.DictReader(catalogue.open(encoding="utf-8", newline=""))) if catalogue.exists() else []
    if kept:
        (LIBRARY / "sheets").mkdir(exist_ok=True)
        sheet(kept, LIBRARY / "sheets" / f"{topic}.jpg")
        old = [row for row in old if row["id"].rsplit("-", 1)[0] != topic] + kept
        with catalogue.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(sorted(old, key=lambda row: row["id"]))
    for kind in ("csv", "jpg"):
        (found / f"{topic}.{kind}").unlink()


if __name__ == "__main__":
    main()
