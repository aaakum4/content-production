# Production pipeline

Production tools run on GitHub Actions, not on a personal computer.

## Stages
1. **Environment check**: `tools/check.sh`, run by `check-environment.yml`.
2. **Templates and media fetching**: Shorts (1080x1920) and long-form (1920x1080).
3. **Prepare and preview**: Whisper captions, then a draft render to review.
4. **Final render**: runs only after the preview is approved.

Built so far: stage 1.

## Decisions
- The repository is public, which makes standard GitHub machines free.
- Each video lives in `projects/<name>/`, replacing `work/reel` from the
  original guide.
- Tool versions are pinned in `package.json` and `tools/requirements.txt`.
- `CLAUDE.md` and `.agents/rules/` are the only instruction files. Leave out the
  `CLAUDE.md` and `AGENTS.md` that `hyperframes init` creates.
- Final renders are started by hand, by entering the preview's run number and
  typing `APPROVE`. They stop if the project or media changed since the preview.
- Source media goes in GitHub Releases, which are public. No paid cloud services
  or external storage for now.
- Regular video rendering may fall outside GitHub's Actions terms. This risk is
  accepted as an experiment: start with lightweight tests and watch for limits.
  Keep the scripts able to run elsewhere in case rendering has to move.
- Workflows do not run on pull requests, so outside contributions cannot start
  them here.
- Never commit or upload credentials. Upload licensed music, sound effects or
  fonts only if their licence allows redistribution. Everything here is public.
- Long-form YouTube videos come first. The old `reel-style.md` is not reused; it
  was made for Roblox shorts.

## Open questions
- **Style guide**: a new one is being written. Templates and media fetching wait
  until it is agreed.
