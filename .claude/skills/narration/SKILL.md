---
name: narration
description: Voice an approved video script with the channel narrator in VoiceStudio, check it on GitHub, fix misread words, and produce the scene audio and word timings that visuals and captions use. Use after a script is approved or when narration changes.
---

# Narration

The narrator is set in `tools/narrator/voice.json`. Never switch voice or engine for one video.

## Script format

`projects/<name>/script.md`: each scene starts with `## 01-hook`. Blank lines split paragraphs,
and each paragraph is one take. Lines starting with `>` are visual notes and are not spoken.
Keep paragraphs to one to four sentences. Write numbers and units the way they should be said.

## Steps

1. Confirm the script is approved.
2. On the Mac, with VoiceStudio open: `python3 tools/narrator/narrate.py projects/<name>`.
   It writes the scene audio and `voice/narration.json`. A cloud session cannot reach
   VoiceStudio's port, so ask the user to run it in Terminal.
3. Ask the user to listen to the whole narration.
4. Upload `voice/*.wav` (not `voice/parts/`) to the GitHub Release `media-<name>`, replacing
   older files with the same name. Create the release as a prerelease if it does not exist.
   Cloud sessions are not allowed to create releases, so there the user uploads the files.
5. Only after the upload, commit and push `voice/narration.json`. This starts the
   "Check narration" workflow, which commits `voice/timings.json`.
6. Read `review` in `timings.json`. For each paragraph, decide whether it was misread:
   - Wrong sound: add the word to `projects/<name>/pronunciation.csv` (`word,say`), or to
     `tools/narrator/pronunciation.csv` if every video needs it, then repeat from step 2.
   - Skipped or garbled: `narrate.py projects/<name> --retake 02-friction.1`, then repeat from step 3.
   - Only heard differently: leave it.

## Rules

- Everything uploaded is public before the video is.
- The engine's weights are licensed for non-commercial use, which suits an unmonetised channel.
  If the channel starts earning, set `monetised` to `true` in `voice.json` and change the engine.
- Go easy on the Mac: never render video or run Whisper there, and never run two narrations at once.
- Time visuals and captions from `timings.json`, not from guesses. Word times are relative to
  their scene; add the scene's `start` for the position in the full narration.
- After a script edit, only changed paragraphs are voiced again, but later scenes move, so
  re-time the scenes that follow.
