"""Makes the thumbnail for every Powertrain video, as a matching set.

    python3 projects/powertrain/thumbnails/make.py            all of them
    python3 projects/powertrain/thumbnails/make.py 02 05a     only these

Each one is a still from the series' own models, with a few big words and a label that says which
video it is for. Needs `npm ci` and FFmpeg, like the video builder.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TEMP = "zz-thumbnails"  # a throwaway project, removed afterwards

HOLE = """{bg: '#7f8a94', draw: d => { let s = `<g transform="translate(1240 560) scale(1.5) translate(-960 -540)">` + D.box(-600, 0, 3000, 1500, '#7f8a94', {r: 0});
 for (let i = 0; i < 12; i++) s += D.box(-280 + i * 240, -200, 26, 1500, '#8f9aa3', {r: 10}); s += D.box(-600, 760, 3000, 34, '#69737c', {r: 0});
 for (const [a, l] of [[.3, 210], [1.4, 150], [2.5, 240], [3.6, 170], [4.5, 220], [5.5, 160]]) { const X = 1060 + 200 * Math.cos(a), Y = 520 + 150 * Math.sin(a); s += D.path(`M${X},${Y} l${l * .5 * Math.cos(a + .3)},${l * .5 * Math.sin(a + .3)} l${l * .5 * Math.cos(a - .3)},${l * .5 * Math.sin(a - .3)}`, '#3a4249', 8); }
 return s + D.shape('M850,470 L930,360 L1010,410 L1110,340 L1190,420 L1290,440 L1250,550 L1300,640 L1160,640 L1090,710 L990,650 L880,670 L910,570 Z', '#0b0e11') + '</g>'; }}"""

# number: (file name, label, words, letter size, models, picture)
THUMBS = {
    "01a": ("engine-1of4-building-a-car-engine", "Engine 1/4", "Why<br>doesn't<br>it <b>melt?</b>", 165, "engine",
            "{engine: 'longblock', view: 'home', cut: 1, fire: 1, water: 1, spin: 150, size: 7.6, ox: -225}"),
    "01b": ("engine-2of4-700-horsepower", "Engine 2/4", "320<br><b>700</b>hp", 175, "engine",
            "{engine: 'full', view: 'home', spin: 100, warm: 1, size: 7.7, ox: -205}"),
    "01c": ("engine-3of4-so-many-shapes", "Engine 3/4", "No<br><b>pistons?</b>", 180, "machines",
            "{draw: d => `<g transform=\"translate(1440 540) scale(1.06) translate(-1240 -540)\">` + M2.rotary(1240, 540, 46, 2.4, {}) + '</g>'}"),
    "01d": ("engine-4of4-what-kills-an-engine", "Engine 4/4", "What<br>did <b>this?</b>", 200, "", HOLE),
    "02": ("clutch-what-a-clutch-really-does", "Clutch", "What's that<br><b>smell?</b>", 140, "clutch", None),
    "03a": ("gearbox-1of2-why-cant-one-gear-do-everything", "Gearbox 1/2", "Why<br><b>six</b><br>gears?", 185, "gearbox",
            "{gearbox: {s12: 1, path: 0}, view: 'home', hide: 'case', spin: 0, size: 6.6, ox: -330}"),
    "03b": ("gearbox-2of2-changing-gear-by-itself", "Gearbox 2/2", "No<br>clutch<br><b>pedal?</b>", 180, "driveline",
            "{draw: d => P2.planetary(1370, 540, 430, {hold: 'none', turn: .5, ink: d.ink})}"),
    "04": ("driveshaft-a-wheel-that-wont-stay-still", "Driveshaft", "Smooth in.<br><b>Wobbly</b> out.", 150, "joint",
            "{joint: {a1: 28, two: 0, turn: 35}, view: 'home', spin: 0, size: 5.4, tx: -1.1, ty: -.6, ox: -190, oy: -130}"),
    "05a": ("differential-1of2-your-wheels-never-agree", "Differential 1/2", "Your<br>wheels<br><b>disagree</b>", 160, "diff",
            "{diff: {turn: 20, roll: 30}, view: 'home', hide: 'case', spin: 0, size: 5.6, ox: -420}"),
    "05b": ("differential-2of2-stop-one-wheel-spinning", "Differential 2/2", "Why<br>only <b>one<br>wheel?</b>", 175, "driveline",
            None),
    "06a": ("wheels-1of2-what-pushes-a-car", "Wheels 1/2", "This<br>isn't<br><b>moving</b>", 180, "tyre",
            "{tyre: {patch: 1, turn: 10}, view: 'home', spin: 0, size: 8.4, ox: -430}"),
    "06b": ("wheels-2of2-more-grip", "Wheels 2/2", "1000hp.<br>No <b>grip.</b>", 165, "tyre",
            "{tyre: {patch: 1, hot: 1, turn: 10}, view: 'under', spin: 0, ox: -300}"),
}
THUMBS["05b"] = THUMBS["05b"][:5] + ("""{draw: d => { let s = D.shape('M1560,-20 H1940 V1100 H1500 Z', '#bfe0ff'); s += P2.topcar(1400, 560, 1.5, {});
 for (let i = 0; i < 5; i++) s += D.circ(1572, 760, 130 + i * 26, 'none', {line: '#ff7a00', lw: 9, o: .9 - i * .17}); return s; }}""",)

STYLE = """<style>
.big{position:absolute;left:90px;top:80px;z-index:50;font:800 %spx/.98 Archivo;font-stretch:115%%;letter-spacing:-.04em;color:#fff;text-shadow:0 0 50px #0e1216,0 0 30px #0e1216,0 0 14px #0e1216}
.big b{color:#ff7a00;font-weight:850}
.which{position:absolute;left:90px;bottom:80px;z-index:50;padding:20px 38px 22px;border-radius:18px;background:#1b4dff;color:#fff;font:750 62px/1 Archivo;font-stretch:110%%;letter-spacing:-.02em}
</style>
<div class="big">%s</div><div class="which">%s</div>
"""
STAGED = {"gearbox", "joint", "diff", "tyre"}
CLUTCH = """<div id="stage" class="full"></div><script src="assets/three.js"></script><script src="assets/models/clutch.js"></script>
<script>
const clutch = Clutch(document.querySelector('#stage'), {duration: SCENE.duration, engineRpm: () => 0, gearboxRpm: () => 0});
Object.assign(clutch.S, {night: 1, heat: 1, open: .1, ...clutch.view(2.9, 2.5, 5.6, .25, .45), ox: -380});
tl.to(clutch.S, {duration: SCENE.duration}, 0); tl.eventCallback('onUpdate', () => clutch.draw(tl.time())); clutch.draw(0);
</script>
"""


def page(label, words, size, model, picture):
    head = STYLE % (size, words, label)
    if picture is None:
        return head + CLUTCH
    files = ["three.js"] + (["models/stage.js"] if model in STAGED else []) + [f"models/{model}.js"] * bool(model)
    files += ["models/film.js", "models/drawings.js"]
    if model == "driveline":
        files = ["models/film.js", "models/drawings.js", "models/driveline.js"]
    scripts = "".join(f'<script src="assets/{file}"></script>' for file in files)
    return f'{head}{scripts}\n<script>\nFilm([["This is a still", 1]], [\n{picture}\n]);\n</script>\n'


def main():
    wanted = sys.argv[1:] or list(THUMBS)
    project = ROOT / "projects" / TEMP
    try:
        for number in wanted:
            name, label, words, size, model, picture = THUMBS[number]
            shutil.rmtree(project, ignore_errors=True)
            (project / "scenes").mkdir(parents=True)
            (project / "script.md").write_text("# Thumbnail\n\n## 01-still\nThis is a still picture for the front of the video.\n")
            (project / "scenes/01-still.html").write_text(page(label, words, size, model, picture), encoding="utf-8")
            subprocess.run([sys.executable, "tools/video/build.py", "prepare", TEMP, "01-still"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
            shots = ROOT / "build" / TEMP / "shots"
            shutil.rmtree(shots, ignore_errors=True)
            result = subprocess.run([ROOT / "node_modules/.bin/hyperframes", "snapshot", f"build/{TEMP}/01-still", "--frames", "2", "--no-end", "-o", shots],
                                    cwd=ROOT, capture_output=True, text=True)
            frames = sorted(shots.glob("frame-*.png"))
            if not frames or "rror" in result.stdout:
                sys.exit(f"{number} failed:\n{result.stdout[-1500:]}{result.stderr[-500:]}")
            target = HERE / f"{number}-{name}.jpg"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", frames[-1], "-vf", "scale=1280:720", "-q:v", "2", target], check=True)
            print(target.name, flush=True)
    finally:
        shutil.rmtree(project, ignore_errors=True)
        shutil.rmtree(ROOT / "build" / TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
