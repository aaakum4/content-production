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
