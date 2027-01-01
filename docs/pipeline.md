# Production pipeline

Production tools run on GitHub Actions, not on a personal computer. Narration is
the exception: it is voiced in VoiceStudio on the Mac, with settings kept light.
Claude handles ideas, research, scripts and image sourcing.

## Stages
1. **Environment check**: `tools/check.sh`, run by `check-environment.yml`.
2. **Templates and media fetching**: Shorts (1080x1920) and long-form (1920x1080).
3. **Narration**: `tools/narrator/narrate.py` voices `script.md` on the Mac.
   Pushing the result starts `check-narration.yml`, which compares the audio with the
   script and saves word timings.
4. **Scenes**: `projects/<name>/scenes/<scene>.html`, timed to the spoken words.
5. **Draft**: `build-video.yml` renders every scene on its own machine, then joins them with the
   narration, captions and quality checks (`tools/video/build.py`).
6. **Final render**: the same workflow, started by hand with quality set to `final`.

Built so far: all except Shorts.

## Decisions
- The repository is public, which makes standard GitHub machines free.
- Each video lives in `projects/<name>/`, replacing `work/reel` from the
  original guide.
- Tool versions are pinned in `package.json` and `tools/requirements.txt`.
- `CLAUDE.md` and `.agents/rules/` are the only instruction files. Leave out the
  `CLAUDE.md` and `AGENTS.md` that `hyperframes init` creates.
- Final renders are started by hand, which is the approval. They stop if any scene still lacks
  graphics or narration, or if the script changed after it was voiced.
- Every long-form video opens with the channel intro (`assets/intro/`), then its own title card, unless the
  owner says otherwise. Add `scenes/00-title.html` and the builder puts both in. Shorts and reels have no intro.
- Photos come from the library in `assets/library/`. Only public domain, CC0 and CC BY are used.
- No music. Sound effects are generated from the numbers on screen, so nothing needs a licence
  and no audio files are stored. They sit under the narration and dip while he speaks.
- Scenes are rendered silent and the narration is added once at the end, so sound never drifts.
- Drafts are full size at 15 frames a second, which halves the wait. Finals run at 30.
- Three.js, GSAP, esbuild and the Archivo font are pinned in `package.json`. The scenes need them,
  and GitHub installs them for each build.
- Source media goes in GitHub Releases, which are public. No paid cloud services
  or external storage for now. Narration is the exception: it is committed as FLAC,
  about 18 MB for ten minutes, so one push hands it over.
- Regular video rendering may fall outside GitHub's Actions terms. This risk is
  accepted as an experiment: start with lightweight tests and watch for limits.
  Keep the scripts able to run elsewhere in case rendering has to move.
- Workflows do not run on pull requests, so outside contributions cannot start
  them here.
- Never commit or upload credentials. Upload licensed music, sound effects or
  fonts only if their licence allows redistribution. Everything here is public.
- Long-form YouTube videos come first. The old `reel-style.md` is not reused; it
  was made for Roblox shorts.
- The narrator is the VoiceStudio voice "better... pls", set in
  `tools/narrator/voice.json`. It copies a friend's voice, with his permission. If he
  withdraws it, stop using the voice for new videos.
- Select **Yes** under "AI use" in YouTube Studio for every video with this narrator.
- Narration uses VoiceStudio's default engine, OmniVoice. Its weights are licensed
  for non-commercial use, which is acceptable while the channel is not monetised.
  Before monetising, switch to an engine such as VoxCPM2.
- Open footage and images come first. Detailed 3D is for how something works, not for filling time.

- The look is set in `.agents/rules/style-guide.md`. It is a starting point: update it after
  each published video, based on what the owner and the audience respond to.
- The narrator speaks at 0.9 speed. At full speed he was faster than every reference video.
