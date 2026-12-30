# Detailed 3D scene

A clutch with real metal, a cutaway and a working diaphragm spring. Use it as the starting
point for other mechanisms. It was timed to `projects/narration-test`.

It needs these files in `assets/`, which are not kept in Git:

- `three.js`: `npx esbuild three-entry.js --bundle --minify --outfile=assets/three.js` (package `three`)
- `gsap.min.js`: from the `gsap` package
- `fonts/archivo.woff2`: `archivo-latin-standard-normal.woff2` from `@fontsource-variable/archivo`
- `narration.wav`: the scene audio joined with the `scene_gap` from `voice.json`

How it works: `S` holds everything that moves, the timeline changes `S`, and `draw(t)` places
every part from it. Parts are linked by geometry, so moving `open` moves the bearing, spring,
pressure plate and disc together. Keep that approach: never animate parts separately.

Render time: about one second per frame on two processor cores without a graphics card.
