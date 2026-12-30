# 3D models

Reusable across the whole series. Each file starts with how to use it.

| Model | Shows |
| --- | --- |
| `clutch.js` | A cutaway clutch with a working diaphragm spring, live rpm, heat, labels and a labelled side view |

`projects/narration-test/scenes/` has working examples of the 3D view and the swing to the side view.

Rules for new models: one state object, one `draw(t)` that places every part from it, and parts linked
by geometry so that moving one moves the rest correctly.
