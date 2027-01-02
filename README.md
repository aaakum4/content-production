# Content Production

**Looking for a finished video? Every download is on one page: [VIDEOS.md](VIDEOS.md)**

The workspace for a general YouTube channel: engineering, cars, science, gaming, sport and
anything else worth explaining. Long-form videos come first, with Shorts later.

## How it works

Three parts share this repository. Each one reads files and leaves files for the next.

| Part | Does | Leaves behind |
| --- | --- | --- |
| **Claude** | Research, fact-checking, script, storyboard, finding footage and images | Script, sources and visual plan |
| **VoiceStudio**, on the Mac | Voices the approved script | One audio file per scene |
| **GitHub Actions** | Word timings, graphics, editing, captions, checks and rendering | Preview, then the final video |

The Mac only voices scripts and plays back results. It never renders video.

## Making a video

| Step | Who | Status |
| --- | --- | --- |
| 1. Research and script | Claude, approved by you | Script format ready; research records not built |
| 2. Storyboard | The visual notes in the script; GitHub shows them as cards | **Working** |
| 3. Narration | You, in VoiceStudio | **Working** |
| 4. Word check and timings | GitHub | **Working** |
| 5. Footage, images and graphics | Claude | **Working**, one scene file each |
| 6. Draft video | GitHub, approved by you | **Working** |
| 7. Final render | GitHub, started by you | **Working** |

## Voicing a script

1. Write `projects/<name>/script.md`. Each `## 01-hook` heading starts a scene, a blank line
   starts a new paragraph, and lines beginning with `>` are visual notes that are not spoken.
2. Open VoiceStudio, then run this from the repository folder:

   ```bash
   python3 tools/narrator/narrate.py projects/<name>
   ```

3. Listen to the files in `projects/<name>/voice/`.
4. Commit and push the `voice` folder. GitHub compares the audio with the script and adds
   `timings.json`, which holds the time of every word and lists any paragraph to listen to again.
5. Pull before making more changes.

To change the wording, edit the script and repeat. Only changed paragraphs are voiced again.

- **A word sounds wrong:** add it to `projects/<name>/pronunciation.csv` as `word,say`.
- **A paragraph came out badly:** add `--retake 02-friction.1` (scene, then paragraph number).

## Building the video

GitHub makes a draft by itself after new narration passes the word check, and whenever scenes change.
Scenes without graphics yet appear as storyboard cards. Only changed scenes are rendered again.

1. On GitHub, open **Actions**, then **Build video**, then the newest run.
2. Read the report, then download the draft at the bottom of the page.
3. When you are happy, open **Actions**, **Build video**, **Run workflow**. Enter the project name and
   choose **final**. That makes the full-quality download for YouTube, kept for 90 days.

The download is one zip named by the video's title, with everything needed to publish:

| File | What it is |
| --- | --- |
| `<Title>.mp4` | The video. YouTube fills in the title from this name |
| `<Title> - Thumbnail A.png` and `<Title> - Thumbnail B.png` | Two designs for YouTube's "Test & compare" |
| `<Title>.srt` | Captions |
| `<Title> - Upload details.txt` | Title, description, chapters, tags and settings to paste |
| `Checks` | The quality report and an overview picture |

To rename everything, change the `**Title:**` line in `publish.md` and build again. To change a thumbnail, edit
`thumbnail.json`, then run `python3 tools/video/thumbnail.py <name>` to see both.

## What has been set up

- **Environment:** pinned versions of HyperFrames, FFmpeg, PyTorch and Whisper, installed and
  tested on GitHub by `check-environment.yml`.
- **Narrator:** the VoiceStudio voice "better... pls". Its settings are in
  `tools/narrator/voice.json`, so every video uses the same voice.
- **Narration:** `narrate.py` on the Mac, and `check-narration.yml` on GitHub.
- **Claude skills:** `.claude/skills/make-video/` covers planning, scripts and quality checks.
  `.claude/skills/narration/` covers voicing.
- **Evidence:** `references/longform/what-works.md` records what the reference videos do well.
- **Video builder:** `tools/video/build.py` and `build-video.yml`.
- **Style guide:** `.agents/rules/style-guide.md`. Reusable 3D models are in `assets/models/`.
- **Thumbnails:** `tools/video/thumbnail.py` draws designs A and B for every long video and story reel.
- **Test project:** `projects/narration-test/` has been through the GitHub word check.

## Main rules

- This repository is public, so scripts and narration can be seen before a video is out.
- Use open footage and images first, then 2D diagrams, then simple 3D. Save detailed 3D
  for showing how something works.
- Use only media whose licence allows reposting. Never commit passwords or keys.
- The narrator's voice model is licensed for non-commercial use. Change it before monetising.
- The narrator is an AI voice, so select **Yes** under "AI use" on every YouTube upload.
- Narration is the only audio kept in Git. Other media goes in GitHub Releases.

## Next

1. Voice the clutch script and make its scenes.
2. Use more of the media library in `assets/library/` (420+ free photos and films).
3. Continue the series in `projects/powertrain/series.md`.

Decisions and their reasons are in [docs/pipeline.md](docs/pipeline.md). Instructions for Claude
are in [CLAUDE.md](CLAUDE.md).
