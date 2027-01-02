# 79 Series dual cab model sheet

Unbadged. 2025 GXL dual cab with the 4.5 litre V8 and five-speed manual. Dimensions below are from the 2.8 litre GXL, which has the same body. Build the chassis first, then hang everything from it.

| Part | Size | Source |
| --- | --- | --- |
| Length x width x height | 5,235 to 5,245 x 1,870 x 1,945 to 1,955 mm (GXL, with flares) | [carsales](https://www.carsales.com.au/research/toyota/landcruiser/2026/gxl/3944ba16-aaa0-4b18-9068-47258352e0ca) |
| Wheelbase | 3,180 mm | Same |
| Track, front and rear | 1,555 and 1,460 mm | Same |
| Front overhang | 850 to 860 mm | Same |
| Clearance | 316 mm | [carsales](https://www.carsales.com.au/research/toyota/landcruiser/2026/gxl/5012eb8e-3ee9-4f87-ac9d-58982c6152ad/) |
| Approach and departure | 33 and 27 degrees | Same |
| Standard tyre | 265/70R16: 777 mm tall, 265 wide, on 16x7 | Same |
| New tyre | 315/70R17: 873 mm tall, 315 wide | Worked out from the size |
| New wheel | Method, 17x8.5, 0 offset, 5x150. Our own 12-window design, no logo | [Method MR305](https://www.prestigetyreandauto.com.au/~37434) |
| Tray and canopy | 1,765 mm tray, 1,500 mm canopy, 401 kg | [ARB](https://www.arb.com.au/product/tcp24ab1aa-1-mits-alloy-evo2-tray-and-canopy-toyota-landcruiser-79-series) |
| Axle limits | 2,300 rear from the factory. New housing rated to 3,150 | [Kit page](https://www.4x4modsaustralia.com.au/Superior-Engineering-SUP-79VCCB-FED3KIT20-Wide-Legal-Bolt-In-Coil-Conversion-3-Inch-Lift-Suits-33-34-Inch-Tyres-Track-Corrected-Chromoly-Diamond-Diff-42T-GVM-Dual-Cab-VSC-Models-LandCruiser-) |
| Bull bar | 1,950 wide, 760 deep, 670 high | [TJM](https://tjm.com.au/tjm-outback-bar-black-steel-070st13o69j) |

Still to find: frame rail depth and spacing, leaf count and length, cab and bonnet dimensions. Use Toyota's body-builder drawings if they can be found.

## Must be right
- Live axle and coils at the front, live axle and leaf springs at the back. After the swap, all bolted on, with no cutting: coils, four links and a sway bar at the back.
- Use the 2023-on face, with round headlights. Match every photo to that year before copying a detail.
- Rear wheels sit 47.5 mm further in on each side until the axle is swapped.
- Tyres raise the axles by 48 mm. Springs raise the body by 75 to 100 mm (model it at 75) and leave the axles alone.
- The snorkel is swapped for a bigger one. It runs up the windscreen pillar and into the airbox. Check which side from photos.
- The winch sits inside the bar, bolted to a plate, rope out through the fairlead.
- Turn the front wheels to full lock and push each axle to full travel. No tyre may pass through a guard.
- Each mod is its own part that can be added, removed and lit blue.
- Engine: V8 with its real turbo layout. Turbo, injectors, front-mount intercooler, airbox, 4 inch pipe, clutch and filter-back exhaust are separate parts. Find reference photos of the engine bay before building it.
- Front brakes: six-piston calipers, seen through the wheel.
- Cab: 11 inch screen, full-length console, UHF handset. Needs its own close-up model.
- 180 litre tank, slim battery behind the rear seat, twin compressor.

## Running numbers
| After | Total cost | Payload left |
| --- | --- | --- |
| Bare | $0 | 1,270 |
| Wheels and tyres | $5,475 | 1,270 (weight not counted) |
| Coil kit, wider axle, fitting | $39,885 | 1,270 (weight not counted) |
| Bar | $43,535 | 1,214 |
| Winch | $45,815 | 1,181 |
| Recovery gear | $46,715 | 1,136 |
| Engine package, snorkel, exhaust, tune | $72,940 | 1,136 (weight not counted) |
| Front brakes | $77,800 | 1,136 (weight not counted) |
| Base and canopy | $104,580 | 735 |
| Drawers and fridge | $109,320 | 595 |
| Roof rack | $110,750 | 550 |
| Water | $110,750 | 470 |
| Screen, console, UHF | $114,500 | 470 (weight not counted) |
| Tank, battery, compressor (cab parts included in weight) | $119,750 | 370 |
| Four people | $119,750 | 70 |
| Bags and food | $119,750 | -30 |
| Van on the ball | $119,750 | -330 |
| Engineering, if 4,200 kg is approved | $126,250 | 360 |

Say on screen: “Extra tyre, axle and engine weight not included. The real overload is greater.” Still to find: how much weight the coil kit adds.

## Built so far
`assets/models/ute79.js`. `show('stock')` and `show('built')` switch the whole build; every mod is its own part.

**Rebuilt on 2 January 2027** after the owner said the first one didn't look right. The body was redrawn from measurements
taken off [56 photos of a 2026 GXL double cab](https://www.carexpert.com.au/car-reviews/2026-toyota-landcruiser-79-series-gxl-double-cab-review)
and a [side view of an older double cab](https://www.vehiclesizes.com/cars/toyota/land-cruiser/land-cruiser-j79-pickup-truck-2004/images/10394-side-view-double-cab-pickup-snorkel-2012).
Those photos were only looked at. None is in the video.

| What was wrong | Now |
| --- | --- |
| Doors ended 0.80 m off the ground | 0.55 m, with the sill at 0.49 m |
| Front doors started too far back | They meet the front guards, 0.6 m behind the front axle |
| Flat, boxy sides | Curved sides with the real crease, rolled bonnet and roof edges, windows leaning in |
| Bonnet scoop | Removed. [Toyota dropped it on the 2023 face](https://www.carsales.com.au/editorial/details/2024-toyota-landcruiser-70-series-five-things-we-love-and-five-we-dont-142109), V8 included |
| Bar grille | Round lamps with light rings, wide diamond mesh, vent above, slots below |
| Plain bumper | Bright middle, dark plastic corners with fog lamps |
| Round arches | Flat-topped plastic flares |
| Silver wheels | The GXL's dark five-spoke alloys |

Front, side, rear and three-quarter stills were checked against the photos. **Not approved. The owner paused this video on 2 January 2027.**

Guesses to confirm: which side each diff sits on, frame rail depth. Simplified: no badges or lettering, engine bay plumbing,
seats, dash buttons, brake lines. Snorkel is on the driver's side (right), from fitting guides.
