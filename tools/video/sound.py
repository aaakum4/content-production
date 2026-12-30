"""Makes a scene's sound effects from code, so they follow the numbers on screen.

A scene lists its sounds in one block, which kit.js also reads for the graphics:

    <script type="application/json" id="sound">
    {"curves": {"engine": [[0, 1000], ["slow down", 1000], ["after:stalls", 0]]},
     "sounds": [{"sound": "engine", "curve": "engine"},
                {"sound": "clunk", "at": "Join them"},
                {"sound": "slip", "from": "squeeze begins", "to": "numbers meet"}]}
    </script>

A time is a number of seconds, a spoken phrase, "phrase#2" for the second time it is said, or
"after:phrase" for the moment it ends. Add "gain" in dB to make a sound louder or quieter.
Needs NumPy.
"""
import json
import re

import numpy as np

RATE = 48000
SOUND_BLOCK = re.compile(r'<script type="application/json" id="sound">(.*?)</script>', re.S)


class SoundError(Exception):
    pass


def plain(text):
    return [w for w in (re.sub(r"[^\w]", "", part).lower() for part in text.split()) if w]


def moment(when, words, duration):
    """Turns a time written in a scene into seconds. Matches moment() in kit.js."""
    if isinstance(when, (int, float)):
        return float(when)
    if when == "end":
        return duration
    phrase, _, nth = when.removeprefix("after:").partition("#")
    want, nth = plain(phrase), int(nth or 1)
    said = ["".join(plain(w["word"])) for w in words]
    for i in range(len(said) - len(want) + 1):
        if said[i:i + len(want)] == want:
            nth -= 1
            if nth == 0:
                return words[i + len(want) - 1]["end"] if when.startswith("after:") else words[i]["start"]
    raise SoundError(f'"{when}" is not spoken')


def curve(points, words, duration, t):
    """A smooth line through [time, value] points. Matches curve() in kit.js."""
    x = [moment(when, words, duration) for when, _ in points]
    y = [value for _, value in points]
    out = np.full_like(t, y[0], dtype=float)
    for a, b, start, stop in zip(x, x[1:], y, y[1:]):
        k = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
        out = np.where(t >= a, start + (stop - start) * k * k * (3 - 2 * k), out)
    return out


# ---------------------------------------------------------------- building blocks

def band(signal, low, high, softness=0.35):
    """Keeps the frequencies between low and high, with gentle edges."""
    f = np.maximum(np.fft.rfftfreq(len(signal), 1 / RATE), 1e-3)
    shape = 1 / (1 + (low / f) ** (2 / softness)) / (1 + (f / high) ** (2 / softness))
    return np.fft.irfft(np.fft.rfft(signal) * shape, len(signal))


def ring(t, tones):
    """Struck metal: (frequency, loudness, seconds to fade) for each tone."""
    return sum(level * np.sin(2 * np.pi * f * t + i) * np.exp(-t / fade)
               for i, (f, level, fade) in enumerate(tones))


def fade(signal, attack, release):
    a, r = int(attack * RATE), int(release * RATE)
    signal[:a] *= np.linspace(0, 1, a) ** 2
    signal[-r:] *= np.linspace(1, 0, r) ** 2
    return signal


# ---------------------------------------------------------------- the sounds, all peaking near 1

def engine(rpm, noise):
    """A four-cylinder engine. It fires twice a turn, and no two cylinders sound quite the same."""
    turns = np.cumsum(rpm) / 60 / RATE
    cycle = turns / 2 % 1  # four strokes take two turns
    out = np.zeros_like(rpm)
    for number, (level, late) in enumerate([(1, 0), (.86, .006), (.95, -.004), (.8, .003)]):
        since = (cycle - number / 4 - late) % 1
        out += level * np.exp(-since * 26) * (np.sin(2 * np.pi * since * 7) + .5 * np.sin(2 * np.pi * since * 19))
        out += level * .55 * np.exp(-since * 34) * noise
    body = band(out, 45, 260) + 1.6 * band(out, 260, 900) + 1.4 * band(out, 900, 3000)  # the upper part is what phones play
    running = np.clip(rpm / 350, 0, 1) ** 1.5  # dies away as the engine stalls
    return body / 1.1 * running * (.55 + .45 * np.clip(rpm / 3500, 0, 1))


def slip(length, noise):
    """Friction faces rubbing: a dry hiss with a faint low moan."""
    t = np.arange(length) / RATE
    rub = band(noise, 700, 3800) * (.75 + .25 * np.sin(2 * np.pi * 23 * t))
    moan = band(noise, 170, 240, .15)
    return rub / 1.6 + moan * 2.2


def grind(length, noise):
    """Gear teeth clashing because they turn at different speeds."""
    t = np.arange(length) / RATE
    pitch = 96 + 22 * np.sin(2 * np.pi * 1.7 * t) + 9 * np.sin(2 * np.pi * 6.1 * t)
    tooth = np.cumsum(pitch) / RATE % 1
    hit = np.exp(-tooth * 9)
    rattle = hit * (np.sin(2 * np.pi * 1130 * t) + .7 * np.sin(2 * np.pi * 1740 * t) + .5 * np.sin(2 * np.pi * 2630 * t))
    uneven = .7 + .3 * np.sin(2 * np.pi * 11 * t + 2 * np.sin(2 * np.pi * 3.3 * t))
    return (rattle * .45 + band(noise, 900, 5200) * hit * 1.1) * uneven


def clunk(length, noise):
    """Heavy parts meeting."""
    t = np.arange(length) / RATE
    thump = np.sin(2 * np.pi * (52 * t + 1.6 * (1 - np.exp(-t * 30)))) * np.exp(-t / .11)
    knock = ring(t, [(410, .35, .05), (735, .22, .06), (1290, .12, .045), (2350, .05, .03)])
    return thump * .9 + knock + band(noise, 300, 2500) * np.exp(-t / .012) * .5


def bite(length, noise):
    """The clutch taking hold: a soft, low thud."""
    t = np.arange(length) / RATE
    low = np.sin(2 * np.pi * (46 * t + 1.1 * (1 - np.exp(-t * 18)))) * np.exp(-t / .16)
    return (low + .35 * np.sin(2 * np.pi * 185 * t) * np.exp(-t / .06)) * np.clip(t / .012, 0, 1)


def pedal(length, noise):
    """A pedal or spring moving: a quiet double click."""
    t = np.arange(length) / RATE
    later = np.maximum(t - .085, 0)
    click = lambda s: ring(s, [(1850, .35, .012), (920, .4, .02), (3200, .15, .008)])
    return click(t) + .7 * click(later) * (t > .085)


def whoosh(length, noise):
    """Air moving with the camera."""
    t = np.linspace(0, 1, length)
    return band(noise, 180, 900) * np.sin(np.pi * t) ** 2.2 * 1.6


def shot(length, noise):
    """Small steel balls hitting metal."""
    random, out = np.random.default_rng(11), np.zeros(length)
    for start in random.uniform(0, length / RATE, int(length / RATE * 26)):
        first = int(start * RATE)
        t = np.arange(min(length - first, int(.12 * RATE))) / RATE
        f = random.uniform(2600, 5200)
        out[first:first + len(t)] += random.uniform(.2, .7) * ring(t, [(f, .6, .02), (f * 1.63, .3, .012)])
    return out


def charge(length, noise):
    """Energy building up: a rising hum with a tremble that speeds up."""
    k = np.linspace(0, 1, length)
    t = np.arange(length) / RATE
    hum = sum(level * np.sin(2 * np.pi * np.cumsum(f * (1 + 1.6 * k ** 2)) / RATE) for f, level in ((70, .8), (140.6, .5), (281, .3), (563, .14)))
    tremble = .72 + .28 * np.sin(2 * np.pi * np.cumsum(7 + 22 * k) / RATE)
    return (hum * .6 + band(noise, 900, 6000) * .9 * k ** 2) * tremble * k ** 1.4


def blast(length, noise):
    """The release: a deep hit, then a rush of air that passes and fades."""
    t = np.arange(length) / RATE
    hit = np.sin(2 * np.pi * (38 * t + 2.6 * (1 - np.exp(-t * 16)))) * np.exp(-t / .34)
    crack = band(noise, 500, 7000) * np.exp(-t / .05) * 1.3
    rush = band(noise, 160, 2400) * np.exp(-((t - .28) / .24) ** 2) * 1.5
    tail = band(noise, 90, 700) * np.exp(-t / .7) * .8 * np.clip(t / .1, 0, 1)
    return hit + crack + rush + tail


# sound: (maker, seconds long when no "to" is given, level in dB under the narration, fade in, fade out)
SOUNDS = {
    "engine": (engine, None, -11, .08, .25), "slip": (slip, 1.5, -9, .25, .35),
    "grind": (grind, .9, -8, .03, .12), "clunk": (clunk, .7, -12, .001, .1),
    "bite": (bite, .9, -14, .004, .1), "pedal": (pedal, .3, -14, .001, .05),
    "whoosh": (whoosh, 1.3, -20, .05, .1), "shot": (shot, 1.5, -20, .01, .1),
    "charge": (charge, 1.5, -13, .2, .03), "blast": (blast, 2.4, -7, .002, .6),
}


def scene_sound(page, words, duration):
    """Returns the scene's mixed effects as an array, or None if it has none."""
    block = SOUND_BLOCK.search(page)
    if not block:
        return None
    plan = json.loads(block[1])
    mix = np.zeros(int(duration * RATE))
    for index, item in enumerate(plan.get("sounds", [])):
        if item["sound"] not in SOUNDS:
            raise SoundError(f"There is no sound called '{item['sound']}'. Use: {', '.join(SOUNDS)}")
        maker, usual, level, attack, release = SOUNDS[item["sound"]]
        start = moment(item.get("at", item.get("from", 0)), words, duration)
        stop = moment(item["to"], words, duration) if "to" in item else (start + usual if usual else duration)
        first, last = max(0, int(start * RATE)), min(len(mix), int(stop * RATE))
        if last - first < RATE // 20:
            raise SoundError(f"'{item['sound']}' at {start:.1f} s has no room before the scene ends")
        noise = np.random.default_rng(100 + index).standard_normal(last - first) * .33
        if maker is engine:
            made = engine(curve(plan["curves"][item["curve"]], words, duration, np.arange(first, last) / RATE), noise)
        else:
            made = maker(last - first, noise)
        mix[first:last] += fade(made, attack, release) * 10 ** ((level + item.get("gain", 0)) / 20)
    return mix
