"""Cuts short pieces out of public domain films on archive.org.

    python3 tools/media/clips.py projects/NAME

Reads PROJECT/clips.csv with the columns file,item,start,seconds.
  start empty    saves a sheet of frames, one every 10 seconds, as media/FILE-frames.jpg
  start filled   saves that piece as media/FILE at 1080p or smaller, without sound
Only for films whose licence has been checked and logged in credits.csv.
"""
import csv
import json
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path


def film(item):
    with urllib.request.urlopen(f"https://archive.org/metadata/{item}", timeout=60) as reply:
        files = json.load(reply)["files"]
    films = [f for f in files if f["name"].lower().endswith((".mp4", ".mpeg", ".mpg", ".ogv"))]
    if not films:
        sys.exit(f"No film found in {item}")
    best = max(films, key=lambda f: (f["name"].lower().endswith(".mp4"), int(f.get("size", 0))))
    print(item, best["name"], best.get("length"), best.get("size"))
    return f"https://archive.org/download/{item}/{urllib.parse.quote(best['name'])}"


def main():
    project = Path(sys.argv[1])
    media = project / "media"
    media.mkdir(exist_ok=True)
    for row in csv.DictReader((project / "clips.csv").open(encoding="utf-8")):
        output = media / row["file"]
        sheet = media / f"{output.stem}-frames.jpg"
        cutting = bool(row["start"].strip())
        if output.exists() or (sheet.exists() and not cutting):
            continue
        url, base = film(row["item"]), ["ffmpeg", "-y", "-v", "error"]
        if cutting:
            run = base + ["-ss", row["start"], "-i", url, "-t", row["seconds"], "-an",
                          "-vf", "yadif=deint=interlaced,scale='min(1920,iw)':-2",
                          "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(output)]
        else:
            run = base + ["-i", url, "-vf", "fps=1/10,scale=240:-2,tile=8x10", "-frames:v", "1", "-q:v", "4", str(sheet)]
        subprocess.run(run, check=True)


if __name__ == "__main__":
    main()
