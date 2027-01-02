"""Makes a video's two thumbnails, A and B, for YouTube's "Test & compare".

    python3 tools/video/thumbnail.py toyota-hilux        previews in the project folder, named by the video's title

The video builder runs this too, and puts full-quality PNGs in the download. Both read projects/<name>/thumbnail.json:

    {"A": {...}, "B": {...}}      two different pictures or ideas, not one picture in two colours

Each design has a background, and up to three things to look at: a subject, a few words, and one cue.
Positions are percentages of the frame, measured to the middle of the thing unless it says otherwise.

    photo     background file in media/, with "x", "y" (which part to keep) and "zoom"; "flip": true mirrors it
    film      background drawn by the series' own models instead: {"models": ["stage.js", "tyre.js"], "three": true, "frame": "{...}"}
    color     background colour or CSS gradient, used behind a subject or instead of a photo
    tone      CSS filter for the background, such as "brightness(.6) saturate(1.2)"
    shade     where to darken the background behind the words: left, right, top, bottom or none
    subject   a cut-out (transparent) file in media/: {"file", "x", "y", "w", "glow": "#fff", "turn": degrees, "flip": true}
    inset     a second photo in a frame: {"file", "x", "y", "w", "h", "turn", "fit": "50% 50%", "line": "#ffd60a"}
    words     3 to 5 big words. <br> is a new line and <b> is the coloured part
    style     "outline" (white with a heavy black edge) or "plate" (black on a solid block)
    at        which corner the words sit in: "left top", "right top", "left bottom", "center top"...
    size      letter height in pixels on a 1920 wide frame, about 190 to 300.   ink: colour of <b>
    arrow     [x1, y1, x2, y2]      circle  [x, y, width, height]      cross  [x, y, size]      cue: their colour

Keep the bottom right corner clear, because YouTube puts the video's length there.
Story reels (story-...) come out upright. Needs `npm ci` and FFmpeg, like the video builder.
"""
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 2_000_000  # bytes; the largest thumbnail YouTube takes
FILM = [["This is a still", 1]]
STYLE = """<style>
.back,.shade{position:absolute;inset:0}.back{background-size:cover}
.words{position:absolute;z-index:40;font:900 var(--size)/.9 Archivo;font-stretch:108%;letter-spacing:-.035em;color:#fff;text-transform:uppercase;white-space:nowrap}
.words b{color:var(--ink);font-weight:900}
.outline i{position:absolute;inset:0;font-style:normal;color:#000;-webkit-text-stroke:calc(var(--size)*.17) #000;stroke-linejoin:round;filter:drop-shadow(0 calc(var(--size)*.05) calc(var(--size)*.06) #000a)}
.outline i b{color:#000}.outline u{position:relative;text-decoration:none}
.plate{line-height:1.04}.plate span{display:table;padding:.02em .16em .06em;margin:0 0 .07em;background:#fff;color:#0b0e11;box-shadow:0 .05em .2em #0008}
.plate span:has(b){background:var(--ink)}.plate span b{color:#0b0e11}
.subject,.inset{position:absolute;z-index:20;transform:translate(-50%,-50%)}.inset{overflow:hidden;border-radius:18px;box-shadow:0 18px 60px #000b}
.cues{position:absolute;inset:0;z-index:45;overflow:visible}
</style>"""


def picture(file, spec):
    flip = "scaleX(-1) " if spec.get("flip") else ""
    x, y = spec.get("x", 50), spec.get("y", 50)
    return (f'<div class="back" style="background-image:url(assets/media/{file});background-position:{x}% {y}%;'
            f'transform:{flip}scale({spec.get("zoom", 1)});transform-origin:{x}% {y}%;filter:{spec.get("tone", "none")}"></div>')


def shade(side, strength):
    if side == "none":
        return ""
    a, b = f"rgba(6,8,11,{strength})", "rgba(6,8,11,0)"
    to = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}[side]
    return f'<div class="shade" style="background:linear-gradient(to {to},{a},{a} 18%,{b} 62%)"></div>'


def words(spec):
    if not spec.get("words"):
        return ""
    side, edge = spec.get("at", "left top").split()
    place = {"left": "left:4%;text-align:left", "right": "right:4%;text-align:right", "center": "left:50%;text-align:center"}[side]
    move = ("translateX(-50%) " if side == "center" else "") + ("translateY(-50%) " if edge == "middle" else "") + f"rotate({spec.get('tilt', 0)}deg)"
    place += {"top": ";top:5.5%", "middle": ";top:50%", "bottom": ";bottom:6%"}[edge] + f";transform:{move}"
    style, text = spec.get("style", "outline"), spec["words"]
    if style == "plate":
        margin = {"left": "", "right": ' style="margin-left:auto"', "center": ' style="margin-left:auto;margin-right:auto"'}[side]
        body = "".join(f"<span{margin}>{line}</span>" for line in text.split("<br>"))
    else:
        body = f"<i>{text}</i><u>{text}</u>"
    return f'<div class="words {style}" style="--size:{spec.get("size", 230)}px;--ink:{spec.get("ink", "#ffd60a")};{place}">{body}</div>'


def cues(spec, width, height):
    colour, out = spec.get("cue", "#ff2a1f"), []
    X, Y = lambda v: v * width / 100, lambda v: v * height / 100
    both = lambda path, line: (f'<path d="{path}" fill="none" stroke="#fff" stroke-width="{line + 16}" stroke-linecap="round" stroke-linejoin="round"/>'
                               f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="{line}" stroke-linecap="round" stroke-linejoin="round"/>')
    if "arrow" in spec:  # a bent arrow with a solid head
        x1, y1, x2, y2 = X(spec["arrow"][0]), Y(spec["arrow"][1]), X(spec["arrow"][2]), Y(spec["arrow"][3])
        length = math.hypot(x2 - x1, y2 - y1)
        bend = spec.get("bend", .22) * length
        cx, cy = (x1 + x2) / 2 - (y2 - y1) / length * bend, (y1 + y2) / 2 + (x2 - x1) / length * bend
        a = math.atan2(y2 - cy, x2 - cx)
        tip = lambda d, r: f"{x2 + r * math.cos(a + d):.1f},{y2 + r * math.sin(a + d):.1f}"
        head = f"M{tip(2.6, 105)} L{x2:.1f},{y2:.1f} L{tip(-2.6, 105)}"
        line = f"M{x1:.1f},{y1:.1f} Q{cx:.1f},{cy:.1f} {x2:.1f},{y2:.1f} {head}"
        out.append(both(line, 34))
    if "circle" in spec:
        x, y, w, h = X(spec["circle"][0]), Y(spec["circle"][1]), X(spec["circle"][2]) / 2, Y(spec["circle"][3]) / 2
        out.append(both(f"M{x - w:.1f},{y:.1f} a{w:.1f},{h:.1f} 0 1 1 {2 * w:.1f},0 a{w:.1f},{h:.1f} 0 1 1 {-2 * w:.1f},0", 20))
    if "cross" in spec:
        x, y, r = X(spec["cross"][0]), Y(spec["cross"][1]), X(spec["cross"][2]) / 2
        out.append(both(f"M{x - r:.1f},{y - r:.1f} L{x + r:.1f},{y + r:.1f} M{x + r:.1f},{y - r:.1f} L{x - r:.1f},{y + r:.1f}", 46))
    return f'<svg class="cues" viewBox="0 0 {width} {height}">{"".join(out)}</svg>' if out else ""


def page(spec, width, height):
    parts = [STYLE, f'<div class="back" style="background:{spec.get("color", "#0e1216")}"></div>']
    if "photo" in spec:
        parts.append(picture(spec["photo"], spec))
    if "film" in spec:
        film = spec["film"]
        files = ["three.js"] * bool(film.get("three")) + [f"models/{m}" for m in film["models"]]
        parts += [f'<script src="assets/{f}"></script>' for f in files]
        parts.append(f"<script>\nFilm({json.dumps(FILM)}, [\n{film['frame']}\n]);\n</script>" if "frame" in film else film["html"])
    else:
        parts.append("<script>tl.to({}, {duration: SCENE.duration}, 0);</script>")
    side = spec.get("shade", spec.get("at", "left top").split()[0] if spec.get("photo") else "none")
    parts.append(shade("top" if side == "center" else side, spec.get("dark", .55)))
    for kind in ("inset", "subject"):
        thing = spec.get(kind)
        for item in thing if isinstance(thing, list) else [thing] * bool(thing):
            at = f'left:{item["x"]}%;top:{item["y"]}%;width:{item["w"]}%;rotate:{item.get("turn", 0)}deg;'
            if kind == "inset":
                parts.append(f'<div class="inset" style="{at}height:{item["h"]}%;border:12px solid {item.get("line", "#fff")};background:url(assets/media/{item["file"]}) {item.get("fit", "50% 50%")}/cover"></div>')
            else:
                glow = item.get("glow")
                edge = " ".join(f"drop-shadow({x}px {y}px 0 {glow})" for x, y in ((7, 0), (-7, 0), (0, 7), (0, -7))) if glow else ""
                parts.append(f'<img class="subject" src="assets/media/{item["file"]}" style="{at}scale:{"-1 1" if item.get("flip") else "1"};filter:{edge} drop-shadow(0 26px 34px #000a)">')
    return "\n".join([*parts, words(spec), cues(spec, width, height)])


def draw(name, letter, spec, target):
    """Draws one design with the video builder's own fonts and models, and saves it as a PNG."""
    upright = build.is_short(name)
    temp = ("story-" if upright else "") + f"zz-thumbnail-{letter.lower()}"  # a throwaway project, removed afterwards
    project, source = ROOT / "projects" / temp, ROOT / "projects" / name
    width, height = (1080, 1920) if upright else (1920, 1080)
    try:
        shutil.rmtree(project, ignore_errors=True)
        (project / "scenes").mkdir(parents=True)
        body = page(spec, width, height)
        (project / "scenes/still.html").write_text(body, encoding="utf-8")
        for file in set(re.findall(r"assets/media/([\w./-]+)", body)):
            (project / "media" / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source / "media" / file, project / "media" / file)
        still = {"scene": "still", "frames": 30, "words": [{"word": w, "start": i * .2, "end": i * .2 + .2} for i, w in enumerate("This is a still".split())]}
        folder = build.prepare(temp, still, "draft")
        shots = folder / "shots"
        result = subprocess.run([ROOT / "node_modules/.bin/hyperframes", "snapshot", folder, "--frames", "2", "--no-end", "-o", shots],
                                cwd=ROOT, capture_output=True, text=True)
        frames = sorted(shots.glob("frame-*.png"))
        if not frames:
            raise ValueError(f"thumbnail {letter} was not drawn.\n{result.stdout[-1500:]}{result.stderr[-500:]}")
        size = "1080:1920" if upright else "1280:720"
        command = ["ffmpeg", "-y", "-loglevel", "error", "-i", frames[-1]]
        subprocess.run([*command, "-vf", f"scale={size}:flags=lanczos", "-pix_fmt", "rgb24", "-compression_level", "9", "-pred", "mixed", target], check=True)
        if target.stat().st_size > LIMIT:  # fewer colours, mixed so finely that it does not show
            subprocess.run([*command, "-filter_complex", f"scale={size}:flags=lanczos,split[a][b];[a]palettegen=stats_mode=single[p];[b][p]paletteuse=dither=sierra2_4a",
                            "-compression_level", "9", target], check=True)
    finally:
        shutil.rmtree(project, ignore_errors=True)
        shutil.rmtree(ROOT / "build" / temp, ignore_errors=True)


def make(name, output):
    """Writes '<Title> - Thumbnail A.png' and B into a folder. Returns their paths."""
    designs = json.loads((ROOT / "projects" / name / "thumbnail.json").read_text(encoding="utf-8"))
    if not {"A", "B"} <= set(designs):
        raise ValueError("thumbnail.json needs two designs, A and B")
    if {k: v for k, v in designs["A"].items() if k in ("photo", "film", "subject", "words")} == {k: v for k, v in designs["B"].items() if k in ("photo", "film", "subject", "words")}:
        raise ValueError("thumbnails A and B are the same design")
    made = []
    for letter in "AB":
        target = Path(output) / f"{build.file_title(name)} - Thumbnail {letter}.png"
        draw(name, letter, designs[letter], target)
        made.append(target)
    return made


def main():
    for name in sys.argv[1:]:
        folder = ROOT / "projects" / name
        with tempfile.TemporaryDirectory() as temp:
            made = make(name, temp)
            for old in folder.glob("*- Thumbnail [AB].jpg"):
                old.unlink()
            for file in made:  # small previews for GitHub; the download holds the PNGs
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", file, "-q:v", "3", folder / f"{file.stem}.jpg"], check=True)
                print(f"projects/{name}/{file.stem}.jpg ({file.stat().st_size // 1000} KB as PNG)", flush=True)


if __name__ == "__main__":
    main()
