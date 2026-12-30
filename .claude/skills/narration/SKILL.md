---
name: narration
description: Voice an approved video script with the channel narrator in VoiceStudio, fix misread words, and produce the scene audio and word timings that visuals and captions use. Use after a script is approved or when narration changes.
---

# Narration

The narrator is set in `tools/narrator/voice.json`. Never switch voice or engine for one video.

## Script format

`projects/<name>/script.md`: each scene starts with `## 01-hook`. Blank lines split paragraphs,
and each paragraph is one take. Lines starting with `>` are visual notes and are not spoken.
Keep paragraphs to one to four sentences. Write numbers and units the way they should be said.

## Steps

1. Confirm the script is approved.
2. On the computer running VoiceStudio: `python3 tools/narrator/narrate.py --check`
3. `python3 tools/narrator/narrate.py projects/<name>`
4. For each line under "Listen to these", decide whether it was misread or only spelled differently.
   Fix misread words in `projects/<name>/pronunciation.csv` (`word,say`), or in
   `tools/narrator/pronunciation.csv` if every video needs it. Then run step 3 again.
5. Ask the user to listen to the whole narration before any visuals are timed to it.
6. Commit `voice/timings.json`. The WAV files stay out of Git; upload them to the project's
   GitHub Release so Actions can build the video.

## Rules

- The engine's weights are licensed for non-commercial use, which suits an unmonetised channel.
  If the channel starts earning, set `monetised` to `true` in `voice.json` and change the engine.
- Go easy on the Mac: never render video there, never run two narrations at once, and only
  voice an approved script. `steps`, `takes` and `rest_seconds` in `voice.json` control the load.
- Time visuals and captions from `timings.json`, not from guesses.
- After a script edit, run step 3 again: only changed paragraphs are voiced, but later scene
  start times move, so re-time the scenes that follow.
