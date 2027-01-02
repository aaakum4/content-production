# Content Production Workspace

## Purpose
This repository is the central workspace for researching, developing, producing and managing YouTube content.

The channel is an experimentation playground. Topics may include engineering, cars, F1, volleyball, gaming and other interesting subjects.

The goal is to create genuinely engaging, high-quality videos rather than generic AI-generated content.

## Working principles
- Prioritise quality, originality, accuracy and audience value.
- Long-form videos must run over 8 minutes. Get there with more substance, never with padding.
- Use research and storytelling to make videos interesting.
- Treat reference videos as style and technique inspiration only.
- Never copy scripts, footage, audio, branding or distinctive creative work.
- Prefer reusable workflows and automation over repetitive manual work.
- Avoid unnecessary complexity and dependencies.
- Keep documentation concise and up to date.

## Project organisation
- `references/`: reference videos and their analysis.
- `projects/`: individual video projects.
- `assets/`: reusable media assets.
- `templates/`: reusable project templates.
- `scripts/`: automation and processing scripts.
- `.agents/rules/`: persistent production and style instructions.
- `exports/`: finished video exports.
- `archive/`: completed or inactive projects.

## Persistent instructions
- Read relevant rules in `.agents/rules/` before beginning production tasks.
- Do not overwrite existing rules or project work without checking first.
- Record important decisions and workflow changes in the repository.
- Treat repository documentation as the source of truth for project-specific decisions.
- Do not assume that conversational context will persist between sessions.

## Next videos
`projects/UPCOMING.md` lists researched ideas. Start from a video's `research.md` and re-check what it says to re-check.
Several chats may work here at once. Pull before starting, change only your own project folders, and pull again before pushing.

`VIDEOS.md` lists every video with its download link. GitHub rewrites it after each build. When the owner says a video is up,
add `**Uploaded:** <date>` under the heading in its `publish.md`.

## Every video
A video is not finished until its project folder in this repository holds both of these:
- `thumbnail.json`, with **two genuinely different thumbnail designs, A and B**, for YouTube's "Test & compare". Follow
  "Titles and thumbnails" in `.agents/rules/style-guide.md`, then run `python3 tools/video/thumbnail.py <name>` and look at both.
  Long videos and Roblox or Reddit **story reels** need them. Engineering and science Shorts need none.
- `publish.md`, with a curiosity-driven title on the `**Title:**` line, other titles, description with chapters and credits, tags and settings.
  It always stays in the project folder on GitHub, also after the video is uploaded. The copy in the download is an extra,
  never a replacement: don't delete, move or ignore the one in the folder.

Every video goes straight from its hook into the content. Never introduce the channel, its name or its creator, on screen
or out loud: no intro, no logo, no title card, no name card. This holds for every video, long or short.

Every downloaded file is named by the video's title. The builder does this from the `**Title:**` line, and the final
download holds the video, captions, both thumbnails and the upload details. Never rename these by hand in a workflow.

Narration is checked twice, and every correction is checked twice again, before a final render. Follow the
`narration` skill and report what was flagged, even when nothing needed changing.

**Every new long-form video must be over 8 minutes long**, measured on the finished video. Single-topic videos stay under
10 minutes, so aim for about 9. Check the length at the script stage, again after voicing, and tell the owner what it is.
This covers every long video whose script was started after 2 January 2027. Earlier ones keep their length. Shorts and
reels are not affected. See "How long" in the `make-video` skill.

3D models follow "3D finish" in `.agents/rules/style-guide.md`: real measurements, real photos beside them, and the
owner's approval before they go into scenes.

Make both thumbnails and `publish.md` without being asked, and send the owner both thumbnails along with the video.

## Development approach
- Work in stages and explain significant decisions.
- Prefer testing a small example before implementing a large workflow.
- Do not install dependencies or modify the production pipeline without explaining why.
- Keep the workflow compatible with macOS and Windows where practical.
- Use GitHub for version control and synchronisation.
- Keep large raw media files and finished renders out of normal Git commits.
