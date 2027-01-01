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

- Open on a claim or question in the first line. No greeting. In long-form videos the channel intro
  and title card play before that line. Shorts and reels have no intro.
- Something is nearly always moving, usually a slow camera move.
- Hold and move slowly to explain. Cut faster, about every 3 to 5 seconds, for real footage.
- Visuals follow the narrator's words, using `timings.json`.
- The last line answers the first.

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
