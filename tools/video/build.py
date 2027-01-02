"""Turns a voiced script and its scene files into a finished video.

Runs on GitHub Actions (build-video.yml). Needs Python 3.10+, FFmpeg and `npm ci`.

    python tools/video/build.py plan clutch             lists the scenes as JSON
    python tools/video/build.py scene clutch 01-hook    renders one silent scene
    python tools/video/build.py finish clutch           joins scenes, adds sound and checks

Reads   projects/NAME/script.md, voice/, scenes/<scene>.html, media/
Writes  build/NAME/ (never committed). Its output folder is the download: the video, captions,
        two thumbnails and upload details, all named by the title in publish.md

A scene without an HTML file becomes a storyboard card showing its visual notes, so a
whole video can be previewed before its graphics exist. Without narration, timings are
estimated from the script and the video is silent.
"""
import argparse
import csv
import hashlib
import html
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/narrator"))
from script_text import NarrationError, read_script  # noqa: E402

VOICE = json.loads((ROOT / "tools/narrator/voice.json").read_text(encoding="utf-8"))
LEAD = 0.3   # each scene appears this long before its first word
TAIL = 1.2   # picture held after the last word of the video
WORDS_PER_SECOND = 163 / 60  # only for estimating before the narration exists
# "minutes" is how long one part may take before it counts as frozen and is started again.
QUALITY = {"draft": {"fps": 15, "render": "draft", "minutes": 14}, "final": {"fps": 30, "render": "delivery", "minutes": 32}}
LOUDNESS = -14  # LUFS, the level YouTube plays at
PART = 10       # seconds; longer scenes are rendered in parts, each on its own machine
PART_3D = 4     # the same for scenes with live 3D, which take far longer to draw
ROOM = -62      # dB; quiet room sound that hides the voice engine's gaps of total silence


SHORT_CSS = "<style>html,body,#root,#scene{width:1080px;height:1920px}</style>"


def is_short(name):
    """Shorts are upright, 1080 x 1920. Their project names start with short-, or story- for Reddit and Roblox stories."""
    return name.startswith(("short-", "story-"))


def thumbnails_wanted(name):
    """Long videos and story reels need two thumbnails to test. Engineering and science Shorts need none."""
    return not name.startswith("short-")


def title_of(name):
    """The video's YouTube title: the Title line in publish.md, or the script's heading until that exists."""
    project = ROOT / "projects" / name
    for file, pattern in ((project / "publish.md", r"^\*\*Title:\*\*\s*(.+)$"), (project / "script.md", r"^# (.+)$")):
        found = file.exists() and re.search(pattern, file.read_text(encoding="utf-8"), re.M)
        if found:
            return found[1].strip()
    return name


def file_title(name):
    """The title as a file name. Windows, macOS and GitHub refuse some characters, so those are left out."""
    title = re.sub(r"\s*[:|]\s+", " - ", title_of(name))
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|#%\x00-\x1f]', "", title)).strip(" .")[:120] or name


class BuildError(Exception):
    pass


def run(command, **options):
    result = subprocess.run([str(part) for part in command], capture_output=True, text=True, **options)
    if result.returncode:
        raise BuildError(f"{Path(command[0]).name} failed:\n{(result.stdout + result.stderr)[-3000:]}")
    return result.stdout + result.stderr


def run_or_retry(command, minutes, attempts=3):
    """Runs a render. The browser it uses freezes now and then, so a stuck one is stopped and tried again."""
    for attempt in range(1, attempts + 1):
        process = subprocess.Popen([str(part) for part in command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, start_new_session=True)
        try:
            log, _ = process.communicate(timeout=minutes * 60)
            if process.returncode == 0:
                return
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            log = f"It froze for {minutes} minutes."
        print(f"Render attempt {attempt} of {attempts} failed:\n{log[-1500:]}", flush=True)
    raise BuildError("The scene could not be rendered.")


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


# ---------------------------------------------------------------- timing

def estimate(script):
    """Stands in for timings.json until the script is voiced."""
    scenes, start = [], 0.0
    for name, paragraphs in script:
        words, clock = [], 0.0
        for paragraph in paragraphs:
            for word in paragraph.split():
                words.append({"word": word, "start": round(clock, 3),
                              "end": round(clock + 1 / WORDS_PER_SECOND, 3)})
                clock += 1 / WORDS_PER_SECOND
            clock += VOICE["paragraph_gap"]
        length = clock - VOICE["paragraph_gap"]
        scenes.append({"scene": name, "start": start, "duration": length, "words": words})
        start += length + VOICE["scene_gap"]
    return scenes


def scene_file(name, scene):
    return ROOT / "projects" / name / "scenes" / f"{scene}.html"


def read_timeline(name, fps):
    """Returns (scenes with frame counts, whether narration exists)."""
    project = ROOT / "projects" / name
    script = read_script(project / "script.md")
    timings, narration = load(project / "voice/timings.json"), load(project / "voice/narration.json")
    if narration:
        key = lambda rows: [(row["scene"], row["sha256"], row["start"]) for row in rows["scenes"]]
        if not timings or key(timings) != key(narration):
            raise BuildError("The narration is newer than its word timings. Wait for the "
                             "'Check narration' workflow, pull, then build again.")
        voiced = [(scene["scene"], [p["text"] for p in scene["paragraphs"]]) for scene in narration["scenes"]]
        if voiced != script:
            raise BuildError("The script changed after it was voiced. Run narrate.py again.")
        scenes = timings["scenes"]
    else:
        scenes = estimate(script)
    # Whole-number frame positions, so rounding never builds up over a long video.
    starts = [round(scene["start"] * fps) for scene in scenes]
    end = scenes[-1]["start"] + scenes[-1]["duration"] + LEAD + TAIL
    ends = starts[1:] + [round(end * fps)]
    for scene, first, last in zip(scenes, starts, ends):
        scene["frames"], scene["first_frame"] = last - first, first
        page = scene_file(name, scene["scene"])
        scene["part"] = PART_3D if page.exists() and "models/board.js" in page.read_text(encoding="utf-8") and "assets/three.js" in page.read_text(encoding="utf-8") else PART
    return scenes, bool(narration)


# ---------------------------------------------------------------- scenes

def visual_notes(name, scene):
    """Pairs each '>' note with the number of the paragraph that follows it."""
    notes, current, paragraph, in_text = [], None, 0, False
    for line in (ROOT / "projects" / name / "script.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current, paragraph, in_text = line[3:].strip(), 0, False
        elif current == scene:
            if line.startswith(">"):
                notes.append((paragraph + in_text, line[1:].strip()))
            elif not line.strip():
                paragraph += in_text
                in_text = False
            else:
                in_text = True
    return notes


def storyboard(name, scene):
    """A plain card for a scene whose graphics are not made yet."""
    lengths = [len([w for w in p.split() if re.search(r"\w", w)])
               for s, paragraphs in read_script(ROOT / "projects" / name / "script.md")
               if s == scene["scene"] for p in paragraphs]
    cards = []
    for number, note in visual_notes(name, scene["scene"]) or [(0, "No visual notes yet")]:
        first = min(sum(lengths[:number]), len(scene["words"]) - 1)
        cards.append((0 if not cards else scene["words"][first]["start"] + LEAD, note))
    body = "".join(f'<p class="note" style="opacity:0">{html.escape(note)}</p>' for _, note in cards)
    return f"""<style>#scene{{background:#0e1216;color:#f4f7f9}}
.note{{position:absolute;left:192px;right:192px;top:380px;font:650 64px/1.2 Archivo;letter-spacing:-.02em;text-wrap:balance}}
.id{{position:absolute;left:192px;top:120px;font:600 32px Archivo;color:#8b96a0}}</style>
<div class="id">Storyboard: {html.escape(scene["scene"])}</div>{body}
<script>const starts={json.dumps([start for start, _ in cards])},notes=document.querySelectorAll('.note');
starts.forEach((s,i)=>{{tl.set(notes[i],{{opacity:1}},s);if(i)tl.set(notes[i-1],{{opacity:0}},s)}})</script>"""


def prepare(name, scene, quality):
    """Lays out one scene as a HyperFrames project. Returns its folder."""
    project, folder = ROOT / "projects" / name, ROOT / "build" / name / scene["scene"]
    shutil.rmtree(folder, ignore_errors=True)
    assets = folder / "assets"
    (assets / "fonts").mkdir(parents=True)
    modules = ROOT / "node_modules"
    shutil.copy(modules / "gsap/dist/gsap.min.js", assets)
    shutil.copy(modules / "@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2",
                assets / "fonts/archivo.woff2")
    for file in ("kit.js", "kit.css"):
        shutil.copy(ROOT / "tools/video" / file, assets)
    source = scene_file(name, scene["scene"])
    body = source.read_text(encoding="utf-8") if source.exists() else storyboard(name, scene)
    if "assets/three.js" in body:
        run([modules / ".bin/esbuild", ROOT / "tools/video/three-entry.js", "--bundle", "--minify",
             f"--outfile={assets / 'three.js'}"])
    for model in set(re.findall(r"assets/models/([\w-]+\.js)", body)):
        (assets / "models").mkdir(exist_ok=True)
        shutil.copy(ROOT / "assets/models" / model, assets / "models")
    for picture in set(re.findall(r"assets/models/(cars/[\w-]+\.webp)", body)):  # ready-made pictures of the 3D cars
        (assets / "models/cars").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "assets/models" / picture, assets / "models" / picture)
    width, height = (1080, 1920) if is_short(name) else (1920, 1080)
    for file in set(re.findall(r"assets/media/([\w./-]+)", body)):
        if not (project / "media" / file).exists():
            raise BuildError(f"{source.name} uses media/{file}, which does not exist.")
        (assets / "media" / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(project / "media" / file, assets / "media" / file)
    clips = {}  # footage is cut into pictures, so that every frame of the video shows exactly the right one
    for file in sorted(set(re.findall(r"assets/media/([\w./-]+\.(?:mp4|webm|mov))", body))):
        frames = assets / "media" / f"{file}.frames"
        frames.mkdir(parents=True, exist_ok=True)
        fps = QUALITY[quality]["fps"]
        run(["ffmpeg", "-v", "error", "-i", project / "media" / file, "-an", "-vf",
             f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}", "-q:v", "3", frames / "%05d.jpg"])
        (assets / "media" / file).unlink()
        clips[file] = {"fps": fps, "count": len(list(frames.iterdir()))}
    length = scene["frames"] / QUALITY[quality]["fps"]
    words = [{"word": w["word"], "start": round(w["start"] + LEAD, 3), "end": round(w["end"] + LEAD, 3)}
             for w in scene["words"]]
    data = json.dumps({"name": scene["scene"], "duration": length, "words": words, "clips": clips}).replace("<", "\\u003c")
    (folder / "index.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{scene["scene"]}</title><link rel="stylesheet" href="assets/kit.css">
<script src="assets/gsap.min.js"></script><script>window.SCENE={data}</script>
<script src="assets/kit.js"></script>{SHORT_CSS if is_short(name) else ""}</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{length:.6f}" data-width="{width}" data-height="{height}">
<div id="scene" class="clip" data-start="0" data-duration="{length:.6f}" data-track-index="0">
{body}
</div></div><script>finishScene()</script></body></html>
""", encoding="utf-8")
    return folder


def fingerprint(folder, quality):
    """Changes only when the scene would look different, so unchanged scenes are reused."""
    digest = hashlib.sha256(quality.encode() + (ROOT / "package-lock.json").read_bytes())
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode() + path.read_bytes())
    return digest.hexdigest()[:32]


def parts(scene, quality):
    """Splits a scene into (first frame, frame count) parts of about PART seconds."""
    count = max(1, round(scene["frames"] / QUALITY[quality]["fps"] / scene.get("part", PART)))
    edges = [round(scene["frames"] * i / count) for i in range(count + 1)]
    return [(a, b - a) for a, b in zip(edges, edges[1:])]


def part_file(name, scene, part):
    return ROOT / "build" / name / f"{scene['scene']}.{part}.mp4"


def count_frames(video):
    return int(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                    "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", video]).strip().strip(","))


def render(folder, scene, quality, part, output):
    settings = QUALITY[quality]
    first, length = parts(scene, quality)[part]
    run_or_retry([ROOT / "node_modules/.bin/hyperframes", "render", folder, "--output", output, "--fps",
         settings["fps"], "--quality", settings["render"], "--start", f"{first / settings['fps']:.6f}", "--end",
         f"{(first + length) / settings['fps']:.6f}", "--no-best-effort", "--sdr", "--quiet"], settings["minutes"])
    frames = count_frames(output)
    if frames != length:
        raise BuildError(f"{output.name} has {frames} frames, but needs {length}.")


# ---------------------------------------------------------------- joining

def effects_track(name, scenes, fps, total, output):
    """Writes every scene's sound effects as one track. Returns False if there are none."""
    import wave

    import numpy as np

    from sound import RATE, SoundError, scene_sound
    track, used = np.zeros(int(total / fps * RATE) + RATE), False
    for scene in scenes:
        page = scene_file(name, scene["scene"])
        if not page.exists():
            continue
        words = [{**w, "start": w["start"] + LEAD, "end": w["end"] + LEAD} for w in scene["words"]]
        try:
            made = scene_sound(page.read_text(encoding="utf-8"), words, scene["frames"] / fps)
        except (SoundError, KeyError, ValueError) as error:
            raise BuildError(f"Sound in {page.name}: {error}") from error
        if made is not None:
            first = int(scene["first_frame"] / fps * RATE)
            track[first:first + len(made)] += made
            used = True
    if used:
        with wave.open(str(output), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((np.clip(track, -1, 1) * 32767).astype("<i2").tobytes())
    return used


def sound_track(name, scenes, fps, total, output):
    """Places every scene's narration at its exact start, adds effects and sets the loudness.

    Effects drop a little whenever the narrator speaks."""
    inputs, chains, labels = [], [], []
    voiced = [scene for scene in scenes if "file" in scene]
    for index, scene in enumerate(voiced):
        inputs += ["-i", ROOT / "projects" / name / "voice" / scene["file"]]
        delay = round((scene["start"] + LEAD) * 1000)
        chains.append(f"[{index}]aresample=48000,adelay={delay}:all=1[a{index}]")
        labels.append(f"[a{index}]")
    mix = ";".join(chains) + f";{''.join(labels)}amix=inputs={len(voiced)}:normalize=0"
    mix += f"[speech];anoisesrc=r=48000:c=pink:a=1:d={total / fps:.3f}:s=5,highpass=f=80,lowpass=f=5000,volume={ROOM + 14}dB[room];" \
           "[speech][room]amix=inputs=2:normalize=0:duration=longest"
    effects = output.with_suffix(".effects.wav")
    if effects_track(name, scenes, fps, total, effects):
        inputs += ["-i", effects]
        mix += (f",apad=whole_dur={total / fps:.3f},asplit[voice][key];[{len(voiced)}][key]sidechaincompress="
                "threshold=0.02:ratio=2.5:attack=40:release=450[under];"
                "[voice][under]amix=inputs=2:normalize=0:duration=longest[mix]")
    else:
        mix += "[mix]"
    raw = output.with_suffix(".raw.wav")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", mix, "-map", "[mix]",
         "-c:a", "pcm_s24le", raw])
    target = f"loudnorm=I={LOUDNESS}:TP=-1.5:LRA=11"
    log = run(["ffmpeg", "-hide_banner", "-i", raw, "-af", target + ":print_format=json", "-f", "null", "-"])
    found = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
         f"{target}:measured_I={found['input_i']}:measured_TP={found['input_tp']}:"
         f"measured_LRA={found['input_lra']}:measured_thresh={found['input_thresh']}:"
         f"offset={found['target_offset']}:linear=true", "-ar", "48000", "-ac", "2", output])
    raw.unlink()
    effects.unlink(missing_ok=True)


def captions(scenes):
    """SubRip captions of up to two short lines, broken at sentence ends."""
    blocks = []
    for scene in scenes:
        block = []
        for index, word in enumerate(scene["words"]):
            block.append(word)
            text = " ".join(w["word"] for w in block)
            following = scene["words"][index + 1] if index + 1 < len(scene["words"]) else None
            if (not following or re.search(r"[.?!]$", word["word"])
                    or len(text) + len(following["word"]) > 76
                    or (len(text) > 45 and re.search(r"[,;:]$", word["word"]))):
                offset = scene["start"] + LEAD
                blocks.append([offset + block[0]["start"], offset + block[-1]["end"], text])
                block = []
    lines = []
    for number, (start, end, text) in enumerate(blocks, 1):
        limit = blocks[number][0] if number < len(blocks) else end + 0.5
        end = max(end, min(limit, end + 0.5))
        if len(text) > 42:  # split into two lines near the middle
            spaces = [m.start() for m in re.finditer(" ", text)]
            middle = min(spaces, key=lambda s: abs(s - len(text) / 2))
            text = text[:middle] + "\n" + text[middle + 1:]
        clock = lambda s: f"{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(s * 1000) % 1000:03}"
        lines.append(f"{number}\n{clock(start)} --> {clock(end)}\n{text}\n")
    return "\n".join(lines)


def inspect(video, fps, scenes, cards, voiced):
    """Looks for faults a viewer would notice. Returns (measurements, warnings)."""
    log = run(["ffmpeg", "-hide_banner", "-i", video, "-vf",
               "blackdetect=d=0.4:pix_th=0.04,freezedetect=n=-60dB:d=5",
               *(["-af", "ebur128=peak=true"] if voiced else ["-an"]), "-f", "null", "-"])
    found, warnings = {}, []

    def is_card(seconds):  # storyboard cards are meant to sit still
        return [s["scene"] for s in scenes if s["first_frame"] <= round(seconds * fps)][-1] in cards

    def where(seconds):
        return f"{int(seconds // 60)}:{seconds % 60:04.1f}"

    for start, length in re.findall(r"black_start:([\d.]+).*?black_duration:([\d.]+)", log):
        warnings.append(f"Black picture at {where(float(start))} for {float(length):.1f} s")
    for start, length in zip(re.findall(r"freeze_start: ([\d.]+)", log),
                             re.findall(r"freeze_duration: ([\d.]+)", log) + ["to the end"]):
        if is_card(float(start)):
            continue
        length = length if length == "to the end" else f"for {float(length):.1f} s"
        warnings.append(f"Nothing moves at {where(float(start))} {length}")
    if voiced:
        summary = log[log.rindex("Summary:"):]
        found["loudness_lufs"] = float(re.search(r"I:\s+(-?[\d.]+)", summary)[1])
        found["peak_dbtp"] = float(re.search(r"Peak:\s+(-?[\d.]+)", summary)[1])
        if abs(found["loudness_lufs"] - LOUDNESS) > 1.5:
            warnings.append(f"Loudness is {found['loudness_lufs']} LUFS instead of {LOUDNESS}")
        if found["peak_dbtp"] > -1:
            warnings.append(f"Sound peaks at {found['peak_dbtp']} dB and may distort")
    return found, warnings


def missing_credits(project):
    used = {path.relative_to(project / "media").as_posix()
            for path in (project / "media").rglob("*") if path.is_file() and path.name != ".gitkeep"}
    credits = project / "credits.csv"
    logged = set()
    if credits.exists():
        with credits.open(encoding="utf-8", newline="") as file:
            logged = {row["file"].removeprefix("media/") for row in csv.DictReader(file)}
    return sorted(used - logged)


def accepted(project):
    """Flagged paragraphs a person has listened to and passed. A new take is heard afresh."""
    path = project / "voice/accepted.csv"
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as file:
        return {(row["paragraph"], row["heard"]) for row in csv.DictReader(file)}


def check_narration(project):
    """Stops a final video while both narration checks still hear a wrong word."""
    rows = (load(project / "voice/timings.json") or {"review": []})["review"]
    wrong = [row["paragraph"] for row in rows
             if row.get("level") == "fix" and (row["paragraph"], row["heard"]) not in accepted(project)]
    if wrong:
        raise BuildError("Both checks heard wrong words in " + ", ".join(wrong) + ". Voice them again, "
                         "or list them in voice/accepted.csv after listening.")


def pack(name, title, output):
    """Adds the two thumbnails and the upload details to the download. Returns what is missing."""
    project, missing = ROOT / "projects" / name, []
    details = project / "publish.md"
    if details.exists():
        text = re.sub(r"\[([^\]]+)\]\((?!http)[^)]+\)", r"\1", details.read_text(encoding="utf-8"))  # links into the repository
        text = re.sub(r"^#+ (?=\w)", "", text, flags=re.M).replace("**", "").replace("`", "")
        (output / f"{title} - Upload details.txt").write_text(text, encoding="utf-8")
    else:
        missing.append("There is no publish.md")
    if thumbnails_wanted(name):
        from thumbnail import make
        try:
            make(name, output)
        except (OSError, KeyError, ValueError, BuildError) as error:
            missing.append(f"The two thumbnails could not be made: {error}")
    return missing


def finish(name, quality):
    fps, project, work = QUALITY[quality]["fps"], ROOT / "projects" / name, ROOT / "build" / name
    scenes, voiced = read_timeline(name, fps)
    clips = [part_file(name, scene, part) for scene in scenes for part in range(len(parts(scene, quality)))]
    absent = [clip.name for clip in clips if not clip.exists()]
    if absent:
        raise BuildError("Not rendered: " + ", ".join(absent))
    title = file_title(name)
    output, checks = work / "output", work / "output/Checks"
    shutil.rmtree(output, ignore_errors=True)
    checks.mkdir(parents=True)
    listing = work / "clips.txt"
    listing.write_text("".join(f"file '{clip.as_posix()}'\n" for clip in clips), encoding="utf-8")
    video = output / (f"{title}.mp4" if quality == "final" else f"{title} - DRAFT.mp4")
    total = sum(scene["frames"] for scene in scenes)
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing]
    if voiced:
        sound = work / "sound.wav"
        sound_track(name, scenes, fps, total, sound)
        command += ["-i", sound, "-af", f"apad=whole_dur={total / fps:.6f}", "-map", "0:v", "-map", "1:a",
                    "-c:a", "aac", "-b:a", "256k"]
    run([*command, "-c:v", "copy", "-t", f"{total / fps:.6f}", "-movflags", "+faststart", video])
    if count_frames(video) != total:
        raise BuildError(f"The joined video has {count_frames(video)} frames, but needs {total}.")
    if voiced:
        (output / f"{title}.srt").write_text(captions(scenes), encoding="utf-8")
    every = max(1, total / fps / 40)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vf",
         f"fps=1/{every:.3f},scale={270 if is_short(name) else 480}:-1,tile={'8x5' if is_short(name) else '5x8'}:padding=6", "-frames:v", "1", "-q:v", "4",
         checks / "overview.jpg"])

    cards = [s["scene"] for s in scenes if not scene_file(name, s["scene"]).exists()]
    found, warnings = inspect(video, fps, scenes, cards, voiced)
    if cards:
        warnings.append("Still storyboard cards: " + ", ".join(cards))
    if not voiced:
        warnings.append("Not voiced yet, so the timing is estimated")
    for row in (load(project / "voice/timings.json") or {"review": []})["review"]:
        if (row["paragraph"], row["heard"]) not in accepted(project):
            warnings.append(f"Possible misreading in {row['paragraph']}: heard \"{row['heard']}\"")
    warnings += [f"No credit logged for media/{file}" for file in missing_credits(project)]
    missing = pack(name, title, output)
    warnings += missing
    length = total / fps
    lines = [f"## {title_of(name)}", "", f"Project `{name}`, {quality}", "",
             f"- Length: {int(length // 60)}:{int(length % 60):02d}, {len(scenes)} scenes, {fps} frames a second"]
    if voiced:
        lines.append(f"- Sound: {found['loudness_lufs']} LUFS, peak {found['peak_dbtp']} dB")
    lines.append("- In the download: " + "; ".join(sorted(f.name for f in output.iterdir() if f.is_file())))
    lines += ["", "**Check these**" if warnings else "**No problems found**", ""]
    lines += [f"- {warning}" for warning in warnings]
    report = "\n".join(lines) + "\n"
    (checks / "report.md").write_text(report, encoding="utf-8")
    print(report)
    if quality == "final" and (cards or not voiced):
        raise BuildError("A final video needs narration and graphics for every scene.")
    if quality == "final" and missing:
        raise BuildError("A final download needs everything for the upload. " + ". ".join(missing))


# ---------------------------------------------------------------- command line

def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("step", choices=["plan", "prepare", "render", "scene", "finish", "title"])
    parser.add_argument("project")
    parser.add_argument("scene", nargs="?")
    parser.add_argument("--part", type=int, help="render only this part, counting from 0")
    parser.add_argument("--quality", choices=QUALITY, default="draft")
    options = parser.parse_args()
    name = options.project.removeprefix("projects/").strip("/")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise BuildError("Give the project folder's name, for example powertrain-02-clutch")
    if options.step == "title":
        return print(file_title(name))
    if options.step == "finish":
        return finish(name, options.quality)
    scenes, _ = read_timeline(name, QUALITY[options.quality]["fps"])
    if options.step == "plan":
        if options.quality == "final":
            check_narration(ROOT / "projects" / name)
        return print(json.dumps([{"scene": scene["scene"], "part": part}
                                 for scene in scenes for part in range(len(parts(scene, options.quality)))]))
    match = [scene for scene in scenes if scene["scene"] == options.scene]
    if not match:
        raise BuildError(f"No scene '{options.scene}' in {name}.")
    folder = ROOT / "build" / name / options.scene
    if options.step != "render":
        prepare(name, match[0], options.quality)
        print(fingerprint(folder, options.quality))
    if options.step != "prepare":
        chosen = range(len(parts(match[0], options.quality))) if options.part is None else [options.part]
        for part in chosen:
            render(folder, match[0], options.quality, part, part_file(name, match[0], part))
    return None


if __name__ == "__main__":
    try:
        main()
    except (BuildError, NarrationError) as error:
        sys.exit(f"Error: {error}")
