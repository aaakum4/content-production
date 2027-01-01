# LS2 model sheet

Build the engine from these numbers. Anything not listed comes from the reference photos, never from a guess.

| Part | Size | Source |
| --- | --- | --- |
| Layout | 90 degree V8, one camshaft in the valley, two valves per cylinder | [Motor Reviewer](https://www.motorreviewer.com/engine.php?engine_id=229) |
| Bore x stroke | 101.6 x 92 mm | [Wikipedia](https://en.wikipedia.org/wiki/General_Motors_LS-based_small-block_engine) |
| Bore spacing | 111.76 mm (4.4 in) | [Jalopnik](https://jalopnik.com/2104205/which-corvette-ls2-v8/) |
| Deck height | 234.7 mm (9.24 in) | [Owner thread](https://www.corvetteforum.com/forums/c6-tech-performance/993701-ls2-technical-specifications-thread.html), confirm |
| Rod length | 154.9 mm (6.1 in) | Same thread, confirm |
| Intake valve | 50.8 mm | Motor Reviewer |
| Exhaust valve | 40.0 mm, but some lists say 39.4 | Confirm |
| Firing order | 1-8-7-2-6-5-4-3 | [Holley](https://www.holley.com/blog/post/gen_iii_gen_iv_ls_engine_specs_dimensions_and_engine_history/) |
| Main caps | Five, each with four vertical and two cross bolts | [AutoSpeed](https://autospeed.com.au/cms/A_111283/article.html) |
| Cam sensor | In the front timing cover | [Street Machine](https://www.streetmachine.com.au/?p=11094) |
| Throttle | Electronic, no cable | Street Machine |

| Bank offset | 24.1 mm, left bank forward | As built |
| Block | 519 mm long, 460 mm wide | As built |
| Head height | 120.2 mm | As built |
| Valve angle, rocker ratio | 15 degrees, 1.7 | As built |
| Pushrod, lifter | 7.385 in long, 0.842 in wide | As built |
| Cam to crank | 4.914 in | As built |
| Main and rod journals | 2.559 and 2.100 in | As built |

"As built" rows came from parts makers' pages and owner lists. Confirm each against a second source before the final.

## Built so far
`assets/models/ls2.js`, a first pass. Everything turns from one number, `S.turn`. Not yet compared with real photos, and not yet approved by the owner. Simplified: casting marks, wiring loom, sensor plugs, hoses, and the exact shape of the covers and manifold.

Still to find: cam lift, overall length, width and height.

## Must be right
- The left and right banks are offset along the crank, because rods share a journal in pairs.
- Cam turns once for every two turns of the crank.
- Lifters sit in the block, pushrods pass through the heads, rockers sit on the heads.
- Eight coils, one per cylinder, on the valve covers, each with a short lead.
- Intake runners cross the valley in long curves. Exhaust ports face out and down.
- Water pump, belt drive and oil filter in the right places. No distributor.
- Use photos of an LS2, not an LS1, LS3 or LT1. Check the caption and the throttle.

## Comparison engine
A plain grey four-cam V8 of the same capacity, as an outline only. Do not model a real maker's engine.
