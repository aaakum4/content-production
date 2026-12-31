# Models the driveline episodes use

**All built on 31 December 2026.** See `assets/models/README.md`. This list records what each one had to get right.

The storyboards for `03a` to `06b` use the pictures below by name. Each follows the rules in
`assets/models/README.md`. Toyota figures come from its 1993 Supra New Car Features book; use its
drawings to check shapes, never on screen.

| Look | Kind | Must get right |
| --- | --- | --- |
| `gearbox` | 3D | Input, layshaft and output shafts; input and output on one line. Ratios 3.827, 2.360, 1.685, 1.312, 1.000, 0.793. Fifth joins input to output and has no pair of its own. All sleeves are on the output shaft line. Slanted teeth. Labelled side view |
| `synchro` | Flat | Sleeve, ring, cone, dog teeth. The ring blocks until the speeds match. Three cones for first and second, two for third and fourth |
| `planetary` | Flat | Sun 36, planets 18, ring 72. Any part can be held |
| `converter` | Flat side view | Two fans, stator, lock-up plate, oil path |
| `joint` | 3D | One or two universal joints on a shaft. Speed follows the real formula, so the wobble is correct. Splines. Labelled side view |
| `cvjoint` | 3D | Cup, inner race, six balls, cage at half the angle, rubber boot |
| `diff` | 3D | Pinion 15 teeth, ring 47, pinion below centre. Frame, spider and side gears; ring speed is always the average. Add-ons: lock collar, plates, vectoring gear. Labelled side view |
| `torsen` | 3D | Fits inside `diff`. Six slanted gears in three pairs |
| `tyre` | 3D and flat | Radius 318 mm. Side view with bristles, patch from under a glass road, layers that peel |

`cvjoint` is `balljoint` in a film shot, and `torsen` is `diff` with `kind: 1`. `synchro`, `planetary` and `converter` are drawings in `driveline.js`.

The `seconds` column is estimated from the word count until each project has `timings.json`.
