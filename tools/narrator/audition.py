"""Makes narrator auditions from a written description of the voice.

Uses Qwen3-TTS VoiceDesign (Apache 2.0). Each seed gives a different voice.
Usage: python tools/narrator/audition.py OUTPUT_FOLDER
"""
import sys
import time
from pathlib import Path

import soundfile
import torch
from qwen_tts import Qwen3TTSModel

MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"

ORIGINAL = (
    "A clean, natural male voice with a neutral American accent, leaning slightly "
    "towards a subtle Australian influence. Mid-to-low pitch, warm and articulate, "
    "with a confident, intelligent and conversational delivery. Sounds like an "
    "engaging communicator explaining something fascinating, rather than a "
    "commercial announcer or generic AI narrator. Clear pronunciation, natural "
    "breathing, varied intonation and well-controlled pacing. Slightly energetic "
    "and curious, but never exaggerated, theatrical or overly dramatic. Modern, "
    "polished and professional, with a relaxed, authentic human quality."
)
SHORT = (
    "Natural American man in his early thirties. Mid-pitched, warm voice with a "
    "little breath and texture. Curious, relaxed and conversational, like a smart "
    "friend explaining something fascinating. Lively, varied intonation, brisk "
    "pace and short pauses. Not an announcer."
)
AUDITIONS = [
    ("original", ORIGINAL, 1),
    ("original", ORIGINAL, 2),
    ("original", ORIGINAL, 3),
    ("short", SHORT, 1),
    ("short", SHORT, 2),
    ("short", SHORT, 3),
]
SCRIPT = (
    "Here's something that bothered me. A Formula One car makes enough downforce "
    "that, in theory, it could drive upside down, along the ceiling of a tunnel. "
    "Everybody repeats that. Almost nobody asks what happens next. So, how long "
    "would you actually have, before the engine stopped?"
)


def main():
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    model = Qwen3TTSModel.from_pretrained(MODEL, device_map="cpu", dtype=torch.float32)
    for name, description, seed in AUDITIONS:
        torch.manual_seed(seed)
        started = time.time()
        audio, rate = model.generate_voice_design(
            text=SCRIPT, language="English", instruct=description
        )
        path = output / f"{name}-{seed}.wav"
        soundfile.write(path, audio[0], rate)
        length = len(audio[0]) / rate
        taken = time.time() - started
        print(
            f"{path.name}: {length:.1f}s of audio in {taken:.0f}s "
            f"({taken / length:.1f}x its length)",
            flush=True,
        )


if __name__ == "__main__":
    main()
