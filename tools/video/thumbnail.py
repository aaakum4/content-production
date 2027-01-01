"""Makes a video's thumbnail from a photo in its media folder.

    python3 tools/video/thumbnail.py toyota-hilux

Reads projects/<name>/thumbnail.json and writes the picture (1280 x 720) beside it:
    file    the picture's name, from the video's title, such as the-truck-that-refuses-to-die-thumbnail.jpg
    photo   file in media/
    words   two to four big words, <br> for a new line and <b> for the orange one
    label   the blue tag in the bottom left corner
    size    letter size, about 150 to 200
    zoom    1 fills the frame; x and y (0 to 100) say which part of the photo to keep
Keep the bottom right corner clear, because YouTube puts the video's length there.
Needs `npm ci` and FFmpeg, like the video builder.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = "zz-thumbnail"  # a throwaway project, removed afterwards

PAGE = """<!-- assets/media/%(photo)s -->
<style>
.pic{position:absolute;inset:0;background:url(assets/media/%(photo)s) %(x)s%% %(y)s%%/cover;transform:scale(%(zoom)s);transform-origin:%(x)s%% %(y)s%%}
.dark{position:absolute;inset:0;background:radial-gradient(120%% 110%% at 0 0,#0e1216e6 0,#0e1216a6 32%%,#0e121600 62%%)}
.big{position:absolute;left:90px;top:80px;z-index:50;font:800 %(size)spx/.98 Archivo;font-stretch:115%%;letter-spacing:-.04em;color:#fff;text-shadow:0 0 50px #0e1216,0 0 30px #0e1216,0 0 14px #0e1216}
.big b{color:#ff7a00;font-weight:850}
.which{position:absolute;left:90px;bottom:80px;z-index:50;padding:20px 38px 22px;border-radius:18px;background:#1b4dff;color:#fff;font:750 62px/1 Archivo;font-stretch:110%%;letter-spacing:-.02em}
</style>
<div class="pic"></div><div class="dark"></div><div class="big">%(words)s</div><div class="which">%(label)s</div>
<script>tl.to({}, {duration: SCENE.duration}, 0);</script>
"""


def main():
    name = sys.argv[1]
    source, project = ROOT / "projects" / name, ROOT / "projects" / TEMP
    settings = {"size": 170, "zoom": 1, "x": 50, "y": 50, **json.loads((source / "thumbnail.json").read_text(encoding="utf-8"))}
    try:
        shutil.rmtree(project, ignore_errors=True)
        (project / "scenes").mkdir(parents=True)
        (project / "media").mkdir()
        shutil.copy(source / "media" / settings["photo"], project / "media")
        (project / "script.md").write_text("# Thumbnail\n\n## 01-still\nThis is a still picture for the front of the video.\n")
        (project / "scenes/01-still.html").write_text(PAGE % settings, encoding="utf-8")
        subprocess.run([sys.executable, "tools/video/build.py", "prepare", TEMP, "01-still"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        shots = ROOT / "build" / TEMP / "shots"
        result = subprocess.run([ROOT / "node_modules/.bin/hyperframes", "snapshot", f"build/{TEMP}/01-still", "--frames", "2", "--no-end", "-o", shots],
                                cwd=ROOT, capture_output=True, text=True)
        frames = sorted(shots.glob("frame-*.png"))
        if not frames:
            sys.exit(f"Failed:\n{result.stdout[-1500:]}{result.stderr[-500:]}")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", frames[-1], "-vf", "scale=1280:720", "-q:v", "2", source / settings["file"]], check=True)
        print(f"projects/{name}/{settings['file']}")
    finally:
        shutil.rmtree(project, ignore_errors=True)
        shutil.rmtree(ROOT / "build" / TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
