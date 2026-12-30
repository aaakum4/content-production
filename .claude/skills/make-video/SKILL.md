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
   thumbnail now. If they are not interesting, change the idea. **Approval.**
2. **Research.** `claims.csv` with `claim,source_url,checked`. Use at least two good sources for
   anything technical. A claim without a source stays out of the script.
3. **Script.** `script.md`, with a `>` line saying what is on screen for every paragraph. **Approval.**
4. **Find visuals.** Search open footage first and log it in `credits.csv`.
5. **Narration.** `narration` skill.
6. **Build scenes** to `timings.json`, then a preview. **Approval.**
7. **Final render, then publishing details:** title, description with credits, thumbnail,
   and "AI use" set to Yes.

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

Score each from 0 to 2 while watching the preview. Fix every 0. Do not publish below 14 out of 18.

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

Also check: no black or broken frames, labels readable on a phone, credits complete.

## After publishing

Wait about a week, then add a row to `references/longform/our-results.md` with the date, title,
views, click-through rate, average percentage watched, the moment most people left, and one thing
to change. Update this file or the style guide only when two or more videos point the same way.
