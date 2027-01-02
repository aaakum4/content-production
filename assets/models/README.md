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

## Driveline models
Made for the gearbox to wheels episodes. Speeds come from the teeth or the geometry, so give one shaft's turn and the rest follows.

| File | Shows |
| --- | --- |
| `studio.js` | Adds soft studio light, real shadows and metal, paint, rubber and glass to `stage.js`. `shoot()` renders a still |
| `ls2.js` | LS2 V8, inside and out, turned by `S.turn`. First pass, needs `studio.js` |
| `ute79.js` | 79 Series dual cab, standard or fully built. First pass, needs `studio.js` |
| `stage.js` | The shared 3D camera, light, blue highlights, labels and gear teeth. The four models below need it |
| `gearbox.js` | Six-speed manual with tooth counts that match the Supra's ratios to 0.1%. Reverse is left out |
| `joint.js` | `Joint`: a driveshaft with one or two universal joints and the real speed wobble. `BallJoint`: a constant velocity joint with a boot |
| `diff.js` | Differential with 15 and 47 teeth, plus a lock, plates, Torsen gears and a vectoring gear |
| `tyre.js` | Tyre and wheel on a glass road: contact patch, water, and layers that peel off |
| `driveline.js` | Flat drawings (`P2.*`): gears, planetary set, synchroniser, torque converter, tyre bristles, rubber on stones, push against speed, grip against slip, wheel, coupe from the side, car from above and on a bend. Options are in the file's comments |

- In a film shot, use `gearbox`, `joint`, `balljoint`, `diff` or `tyre` with a `view`. `projects/powertrain-03a-gearbox/scenes/04-box.html` is a working example.
- Shown for clarity, not to scale: the differential's near end is opened up, and the push chart assumes 5% is lost on the way. With the tyres' limit at 9,300 newtons the lines cross at 82 km/h.
- `live: {f: (model, d) => text, label}` shows a number read from the model. `over: (d, model) => svg` draws on top of a 3D shot.
- `clip: 'assets/media/file.mp4'` plays footage. The builder cuts it into pictures, so keep files short and at 1080p.

## Boards: storyboard frames that move
- `board.js` plays a storyboard as a scene, one frame for each paragraph. Each piece of a drawing arrives on the word it belongs to. Numbers climb, lines draw themselves, cars roll in, and photos push in slowly. The long list of options is at the top of the file.
- `cars.js` has nine unbadged 3D cars (`Cars`), a Japanese show truck (`Deko`) and a plain V8 for comparing shapes (`PlainV8`). All need `studio.js`.
- `cars/` holds ready-made pictures of those cars, body and wheel apart, for flat shots. The builder copies the ones a scene uses.
- Shorts are upright, 1080 x 1920, with words on screen. The builder does this for any project whose name starts with `short-`.
