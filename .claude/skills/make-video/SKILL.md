---
name: make-video
description: Plan, write and check a long-form YouTube video for this channel, from the idea to the publishing details. Use when starting a video, writing or reviewing a script, planning shots, judging whether a video is good enough to publish, or recording what was learned after publishing.
---

# Making a video

Read `.agents/rules/style-guide.md` for the look and `references/longform/what-works.md` for the
evidence behind these rules. Use the `narration` skill to voice the script.

## Order of work

Each step ends with files in `projects/<name>/`. **Stop for the owner's approval where marked.**

1. **Idea.** One sentence: the question the viewer will have answered. Draft the title and
   two different thumbnails now. If they are not interesting, change the idea. **Approval.**
2. **Research.** `claims.csv` with `claim,source_url,checked`. Use at least two good sources for
   anything technical. A claim without a source stays out of the script.
3. **Script.** `script.md`, with a `>` line saying what is on screen for every paragraph. Long-form must come
   out over 8 minutes: count the words and see "How long" below. **Approval.**
4. **Find visuals.** Search open footage first and log it in `credits.csv`. If a 3D model is a main part of the video,
   write `model.md` and follow "3D finish" in the style guide. **Approval** of the model before any scene uses it.
5. **Narration.** `narration` skill. Add up the real length afterwards. If a long video is 8 minutes or less, go back to
   the script before building scenes.
6. **Build scenes** to `timings.json`, then a preview. **Approval.** The first scene is the hook. Never add an
   intro, logo, title card or name card, and never introduce the channel or its creator.
7. **Final render, then publishing details:** title, description with chapters, credits and
   three hashtags, tags (under 500 characters), and "AI use" set to Yes, saved as `publish.md`, which stays in the
   project folder for good. Then two different
   thumbnail designs in `thumbnail.json`, following "Titles and thumbnails" in the style guide. Run
   `tools/video/thumbnail.py <name>` and look at both at phone size. Push them all. The final download holds everything
   for the upload, named by the title. Shorts need no thumbnails, except Roblox and Reddit story reels (`story-...`).

## Script

- **First line:** a surprising claim or a question. Never a greeting.
- **First 30 seconds:** show the problem and why the obvious answer fails.
- **One idea per section.** Each section answers one question and raises the next. Join sections
  with "but" or "so", never "and then".
- **Start from something familiar**, then add one new part at a time. Name a part only when the
  viewer needs it.
- **Say numbers as comparisons** people can picture.
- **Short sentences**, about 16 words on average. Read every line aloud.
- **Last line** answers the first. Stop there.
- Cut anything that does not help answer the question, even if it is interesting.

## Make the point obvious

A viewer should never wonder what they are looking at or why it matters. For every part, in this order:

1. **Ask the question** it answers, out loud and on screen: "What does the squeezing?"
2. **Say its one job** in a short, plain sentence before showing how it works.
3. **Show what happens without it.** This is the quickest way to make a purpose clear.
4. **Tell the viewer where to look** just before the thing moves: "Watch the middle of the spring."
5. **Sum it up** in one line they could repeat to a friend.

Do not let a clever twist replace the point. If a viewer remembers the surprise but not what the part
is for, rewrite it. Use the plain word every time instead of hinting.

## Making scenes

One file per scene: `projects/<name>/scenes/<scene>.html`, holding only styles, markup and a script.
The builder adds the page, fonts, colours and timeline (`tools/video/kit.css`, `kit.js`).

- Time everything from the words: `tl.to(x, {...}, at('friction disc'))`. A phrase that is not
  spoken stops the build. Never type a time in seconds.
- Sound effects are made from code (`tools/video/sound.py`) and listed in the scene's `sound` block:
  engine, slip, grind, clunk, bite, pedal, whoosh, shot. The engine follows the same rpm curve as the
  number on screen. No music. Use a sound only when something visible causes it.
- Use a model from `assets/models/` where one exists. Copy `projects/narration-test/scenes/` to start.
- Pictures and clips go in `projects/<name>/media/` and are used as `assets/media/<file>`. Log each
  one in `credits.csv`.
- Pushing scenes to `main` builds a draft. Look at the overview picture and report before sharing it.

## How long

**Every new long-form video must be over 8 minutes long.** The owner set this on 2 January 2027, for every long video whose
script was started after that day. Shorts and reels are not affected.

- **Single-topic videos** (a car, a race, a story, one engine): over 8 and under 10 minutes.
- **Deep mechanism series** like Powertrain: over 8 and up to 20 minutes, using the order below.

Finished videos run at 187 to 202 words a minute. Write 1,700 to 1,850 words for a single-topic video, which is about 9 minutes.
Under 1,650 words is too close to 8 minutes to be safe.

Never reach 8 minutes by padding, repeating or slowing down. If a script is short, research more: another question the viewer
would ask, the other side of the story, what happened next, a worked example. If the subject still can't fill 8 good minutes,
tell the owner and suggest a wider angle or a Short instead.

## How deep to go

For the deep series, take the viewer down in this order:

1. **The simple version.** Someone who knows nothing understands the whole idea by about the
   halfway point. Say plainly that they now understand how it works.
2. **The parts most explanations skip.** Go through what is left, one part at a time, each with
   the problem it solves.
3. **Materials.** What each important part is made of, why that and not the obvious alternative,
   and what goes wrong without it. Always after the process, never before.
4. **Limits and failure.** How much it can take, how it wears and what that feels like.
5. **Handover.** Answer the opening question, then lead to the next part.

The deep half may stretch the viewer, but every paragraph starts from something already
explained. Leave no visible part unexplained: if it is on screen, the viewer learns what it does.

## Showing how something works

Use this pattern for engines, clutches, gearboxes and other mechanisms:

1. **Real thing:** full-screen footage or photo, so the viewer knows where it is.
2. **3D:** the detailed model, moving, while the narrator says what it does.
3. **Labelled side view:** the camera swings round to a flat cutaway on a pale background. The
   motion slows or stops and the parts are named one at a time.
4. **Back to 3D:** the camera swings back and the mechanism runs again. Now the viewer knows
   what each part is.
5. **Why it matters:** return to the real thing, or to the live number that has changed.

Keep it as one model and one camera move, so the viewer never loses their place. Leave out
step 3 when there are fewer than four parts to name.

## Is it good enough?

Score each from 0 to 2 while watching the preview. Fix every 0. Do not publish below 16 out of 20.

| Check | 2 means |
| --- | --- |
| Hook | The first 10 seconds make you want the answer |
| Clarity | A 14-year-old could explain it afterwards |
| Truth | Every claim has a source, and mechanisms move correctly |
| Pictures | Every shot shows what is being said, not just decorates it |
| Variety | No two scenes in a row look the same |
| Movement | Nothing sits still for more than about 4 seconds without a reason |
| Sound | The voice is clear, every word is right, and music stays underneath |
| Originality | It has an angle, example or picture no other video has |
| Ending | It answers the opening question and stops |
| Title and thumbnails | Two different designs, readable at phone size, that add to the title and are true |

Also check: no black or broken frames, labels readable on a phone, credits complete.

## After publishing

Wait about a week, then add a row to `references/longform/our-results.md` with the date, title,
views, click-through rate, average percentage watched, the moment most people left, and one thing
to change. Update this file or the style guide only when two or more videos point the same way.
