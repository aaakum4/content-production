# 3D models

Reusable across the whole series. Each file starts with how to use it.

| Model | Shows |
| --- | --- |
| `clutch.js` | A cutaway clutch with a working diaphragm spring, live rpm, heat, labels and a labelled side view |
| `car.js` | A see-through rear-wheel-drive car, showing where each powertrain part sits |

`projects/narration-test/scenes/` has working examples of the 3D view and the swing to the side view.

Rules for new models: one state object, one `draw(t)` that places every part from it, and parts linked
by geometry so that moving one moves the rest correctly.

- `engine.js`: a straight six with the 2JZ's bore, stroke, rod and firing order. Parts can be added one at a
  time, cut open, run, lit blue or labelled. `VIEW.side` is the labelled side view.
- `cylinder.js`: one cylinder as a flat drawing. One number, `S.turn`, moves the piston, valves, gas and flame.

`storyboard.csv` in a project lists the picture, camera setup and on-screen words for every paragraph.

## Film: a scene as a list of shots
`film.js` plays one shot per script paragraph, timed from the spoken words. Load it with `drawings.js`, plus whichever models the shots use. The engine episodes (`projects/powertrain-01a-engine/scenes/`) are working examples.
- `Film(OPENS, [shots])`: `OPENS` holds the first words of each paragraph, so each shot starts when its paragraph is spoken.
- A shot has one picture: `engine`, `cylinder`, `car`, `photo`, or `draw: d => svg`. It can also have `title`, `say` (changing titles), `mark` (heat, pressure, speed, friction), `count` (a running number) and `go` (changes that start on a spoken phrase).
- `drawings.js` has flat shapes (`D.*`). `machines.js` has turbo, superchargers, rotary and cylinder layouts (`M2.*`).
- Build one long project per push. GitHub allows 256 render jobs in a run, and each engine part uses about 160.
