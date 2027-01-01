# Content Production Workspace

## Purpose
This repository is the central workspace for researching, developing, producing and managing YouTube content.

The channel is an experimentation playground. Topics may include engineering, cars, F1, volleyball, gaming and other interesting subjects.

The goal is to create genuinely engaging, high-quality videos rather than generic AI-generated content.

## Working principles
- Prioritise quality, originality, accuracy and audience value.
- Do not pad videos to reach an arbitrary duration.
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

## Every video
A video is not finished until its project folder in this repository holds both of these:
- `<video-title>-thumbnail.jpg`, 1280 x 720, named after the video's title so it is easy to recognise once downloaded. Never just `thumbnail.jpg`. Describe it in `thumbnail.json` and run `python3 tools/video/thumbnail.py <name>`.
- `publish.md`, with the title, other titles, description with chapters and credits, tags, thumbnail link and settings.

Every long-form video opens with the channel intro, then its title card, unless the owner says otherwise for that video.
Add `scenes/00-title.html` (copy one from a Powertrain project) and the builder puts both in. Shorts and reels never have
the intro. Chapter times, and anything placed by time, must allow for it.

Narration is checked twice, and every correction is checked twice again, before a final render. Follow the
`narration` skill and report what was flagged, even when nothing needed changing.

Single-topic videos stay under 10 minutes. 3D models follow "3D finish" in `.agents/rules/style-guide.md`: real
measurements, real photos beside them, and the owner's approval before they go into scenes.

Make the thumbnail and `publish.md` without being asked, and send the owner the thumbnail along with the video.

## Development approach
- Work in stages and explain significant decisions.
- Prefer testing a small example before implementing a large workflow.
- Do not install dependencies or modify the production pipeline without explaining why.
- Keep the workflow compatible with macOS and Windows where practical.
- Use GitHub for version control and synchronisation.
- Keep large raw media files and finished renders out of normal Git commits.
