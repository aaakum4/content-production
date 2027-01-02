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
   It writes one FLAC file per scene and `voice/narration.json`. A cloud session cannot
   reach VoiceStudio's port, so ask the user to run it in Terminal.
3. Ask the user to listen to the whole narration.
4. Commit and push the whole `voice/` folder together. This starts the "Check narration"
   workflow, which commits `voice/timings.json`. Pull before continuing.
5. Read `review` in `timings.json`. Every paragraph is heard twice, by two different models, and
   compared with the script word by word. Spelling differences that can't be heard are ignored, and anything both got wrong
   is heard a third time by the largest model. `fix` means all three heard a wrong word: voice it again.
   `listen` means one was unsure, or it is a name: look into every one and say what you decided.
   - Wrong sound: add the word to `projects/<name>/pronunciation.csv` (`word,say`), or to
     `tools/narrator/pronunciation.csv` if every video needs it, then repeat from step 2.
   - Skipped or garbled: `narrate.py projects/<name> --retake 02-friction.1`, then repeat from step 3.
   - Only heard differently: ask the user to listen to that line, then add it to
     `voice/accepted.csv` (`paragraph,heard,reason`, with `heard` copied from `timings.json`).
     If the owner hands that decision to you, accept only lines whose meaning is unchanged, and write in `reason` who decided
     and that nobody listened. Anything that sounds wrong is voiced again.
6. **After any correction, check again, then check everything.** A new take goes through both checks
   by itself when it is pushed. Repeat steps 2 to 5 until no `fix` is left and every `listen` is
   explained. Then run "Check narration" by hand with the project's name, which checks the whole
   narration again from the start, because a new take can move or change what is around it. If that
   finds anything, correct it and run the whole check again. Ask the user to listen to every
   corrected line. Do not start the final render until a whole check comes back clean after the
   last correction. This applies even when only one word was changed.
7. Last, ask the user to play the whole narration once with the script open. Software cannot hear
   a wrong stress ("lead" the metal, "lead" the race) or an odd tone. Never say the narration is
   free of errors without saying which checks it passed and who listened.

## Rules

- A final video does not build while a `fix` is open. Never work around that.
- To check finished narration again from the start, run "Check narration" by hand with the project's name.
- Pushed narration is public before the video is. No other audio belongs in Git.
- The engine's weights are licensed for non-commercial use, which suits an unmonetised channel.
  If the channel starts earning, set `monetised` to `true` in `voice.json` and change the engine.
- Go easy on the Mac: never render video or run Whisper there, and never run two narrations at once.
- Time visuals and captions from `timings.json`, not from guesses. Word times are relative to
  their scene; add the scene's `start` for the position in the full narration.
- After a script edit, only changed paragraphs are voiced again, but later scenes move, so
  re-time the scenes that follow.
