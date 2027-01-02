# Style guide

Agreed with the channel owner on 30 December 2026. Clean and minimal, but never bland.

## Always the same

- **Font:** Archivo (open licence). Titles heavy and wide, labels semi-bold.
- **Labels:** short words on a thin line ending in a dot on the part itself. They appear on the
  word that names the part and leave when the narration moves on.
- **Colour means something:** blue `#1b4dff` is "look here", orange `#ff9d00` to `#ff5a00` is heat
  or force. Nothing else gets a highlight colour.
- **Live number:** when a video is about a quantity, keep it on screen and let it change.
- **Narrator:** the voice in `tools/narrator/voice.json`, at the speed set there.

## Changes with the subject

- **Background:** pale `#eef1f3`, near-black `#0e1216`, or a full-screen photo or clip. Change it
  when the subject changes, so no two scenes in a row feel the same.
- **Photos and clips fill the whole frame.** Never put them on a grey or white page. Labels go
  straight on top. Leave out images too small to look sharp at 1920x1080.

## Choosing a visual

Use the first one that shows the point properly:

1. Open footage or photo, full screen, labelled if needed
2. 2D diagram, chart or sketch
3. Simple 3D
4. Detailed 3D, only for how something works: one or two key moments in a video, about 60 to
   90 seconds for every 10 minutes of video

For mechanisms, follow the 3D, labelled side view, then 3D pattern in the `make-video` skill.

Mechanisms must be correct. Parts push each other the way they do in reality; check this against
a source before building. Say when movement is exaggerated or a number is illustrative.

## 3D finish

Agreed on 1 January 2027: keep the style, but make everything look more refined. A viewer who owns the car or
engine should find nothing wrong with it.

- **Start with a model sheet.** Write `projects/<name>/model.md` with real measurements, a source for each, and a
  list of what must be right. `projects/ls-engine/model.md` is the example.
- **Copy real photos, not memory.** Use at least three photos of the exact model and year: front, side and close-up.
- **Shape first.** Right proportions, then real edges: rounded corners, panel gaps, bolts, hoses, casting marks, seams.
- **Materials differ.** Cast aluminium, machined steel, rubber, paint and glass must each look different in the same light.
- **Light it like a photo.** Soft key light, rim light, shadows where parts touch, and a background that suits it.
- **Parts never pass through each other.** Check the full range of movement: steering lock, suspension travel, a full engine cycle.
- **Compare before building scenes.** Put a still beside the photo from the same angle and fix what differs. Send the
  owner that comparison and a slow turn of the model for approval.
- **Say what is simplified** in `model.md`, and never let the camera rest on it.
- Flat drawings and labels get the same care: even line weights, aligned text, nothing touching the edge.

## Pace

- Open on a claim or question in the first line, from the first frame. No greeting, channel intro, logo, title card
  or name card, and never introduce the channel or its creator. The hook runs straight into the content.
- Something is nearly always moving, usually a slow camera move.
- Hold and move slowly to explain. Cut faster, about every 3 to 5 seconds, for real footage.
- Visuals follow the narrator's words, using `timings.json`.
- The last line answers the first.

## Titles and thumbnails

Agreed on 2 January 2027. Every long video and every Roblox or Reddit story reel gets one strong title and two thumbnails.

- **Title:** makes someone curious enough to click, and the video answers it. Under about 60 characters where possible.
- **Title and thumbnail work together.** The thumbnail adds something the title leaves out. Never print the title on it.
- **A and B are different ideas**, not the same picture recoloured: a different photo, subject, layout and phrase.
  Usually A is the main subject with a few bold words, and B a second hook: a comparison, a close-up, a number, a person.
- **One dominant subject**, large and recognisable at phone size. At most three things to look at: subject, words, one cue.
- **3 to 5 words**, heavy capitals, with a black outline (`outline`) or a solid block behind them (`plate`). Never thin text on a busy photo.
- **One cue at most:** an arrow, a circle or a cross, pointing at the thing the words are about.
- **Strong contrast:** white or black words with one bright colour (yellow, orange or red) against the picture.
- **Curious, never misleading.** Every number, claim and picture is true and in the video. A question mark is for real questions.
- Nothing important in the bottom right corner, where YouTube prints the length.
- **Story reels** are upright (1080 x 1920) and go further with the clickbait: a face or character reacting, the unfair moment,
  and words that stop just before the twist. Never give the ending away.
- Shrink both to 320 pixels wide and check them next to each other before sending them.

Designs are written in `projects/<name>/thumbnail.json`. `tools/video/thumbnail.py` explains every setting.

## Credits

Nothing on screen. Log every outside image, clip, sound and model in `projects/<name>/credits.csv`
with these columns: `file,title,creator,licence,source_url,used_at`. Build the credits in the video
description from that file. If an asset is not in the log, it does not go in the video.

## Reference videos

These are for technique only. Never copy their art, layouts or scripts.

| Channel | What to learn |
| --- | --- |
| Kurzgesagt | Strong first line, constant motion, one meter running through a video |
| Animagraffs | Continuous camera, everything faded except the part being explained |
| Formula 1, "F1 Car vs Road Car" | Footage and diagrams sharing one label style, ending that answers the opening |
