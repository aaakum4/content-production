// A six-speed manual gearbox with the Supra's ratios (3.827, 2.360, 1.685, 1.312, 1.000, 0.793), laid out in
// the order Toyota draws it. Reverse is left out. Input on the left. Needs three.js and stage.js.
//   s12, s34, s56   the sleeves: -1 locks the left gear, 1 the right, 0 neither.  Left to right the gears are
//                   5 (the input itself), [s56], 6, 4, [s34], 3, 2, [s12], 1
//   turn            degrees the input shaft has turned; everything else follows from the teeth
//   path            0 to 1 draws the route the power takes through the locked gear
//   reverse         1 draws that route from the wheels' end      coast  a gear number: in neutral, the output turns at that gear's speed
//   apart           0 to 1 pulls the three shafts away from each other         stick  -1 to 1 tilts the lever
const TEETH = {drive: [25, 34], 1: [45, 16], 2: [33, 19], 3: [31, 25], 4: [27, 28], 6: [21, 36]}; // [output side, layshaft]
function gearRatio(g) { return g === 5 ? 1 : TEETH.drive[1] / TEETH.drive[0] * TEETH[g][0] / TEETH[g][1]; }
function Gearbox(host) {
  const C = 1.62, X = {drive: -2.35, 6: -1.45, 4: -.8, 3: .25, 2: .9, 1: 1.95}, SX = {s56: -1.9, s34: -.275, s12: 1.425}, W = .36, SLANT = .36;
  const st = Stage(host, {S: {s12: 0, s34: 0, s56: 0, path: 0, apart: 0, stick: 0, jam: 0, reverse: 0, coast: 0},
    VIEW: v => ({home: v(4.6, 3.6, 8.6, .1, -.5, 0, 6.5), front: v(-7, 2.6, 6, -.4, -.5, 0, 6.4), close: {...v(2.2, 1.6, 4.6, .5, 0, 0, 3.4), ox: -300}, sleeve: {...v(-1.5, 1.7, 3.6, -.15, .1, 0, 2.3), ox: -300}, tail: {...v(8, 2, 4, 2.4, -.2, 0, 4.4), ox: -300}, top: v(1.5, 9, 3, 0, -.5, 0, 5), side: {az: 0, el: 0, size: 5.5, tx: 0, ty: -.62, tz: 0, fov: 8, ox: 0, side: 1}}),
    LABELS: {input: ['Input shaft', [-3.2, .1, .1], [150, -170], [-3.2, .16, 0], [270, 250]], lay: ['Layshaft', [-.2, -C, .5], [-40, 250], [-2.45, -C, .3], [270, 960]], output: ['Output shaft', [3.0, .1, .1], [60, -210], [3.05, .16, 0], [1690, 250]], sleeves: ['Sleeves', [SX.s34, .72, .2], [-40, -230], [SX.s34, .74, 0], [900, 170]], forks: ['Forks', [SX.s12, 1.0, 0], [160, -170], [SX.s12, .95, 0], [1330, 90]], dog: ['Dog teeth', [.02, .4, .27], [260, -300]], ring: ['Synchroniser ring', [1.61, .2, .42], [240, 210]], gears: ['Gears', [.9, .9, .4], [120, -200], [1.95, .9, 0], [1620, 140]]},
    from: {input: [-7, 0, 0], lay: [0, -5, 0], output: [7, 0, 0], case: [0, 0, 7], forks: [0, 6, 0], gears: [0, 5, 0], sleeves: [0, 5, 0]}});
  const {T, PI, mats, add, spinner, cyl, box, ring, lathe, tube, gear, part, model, S} = st, steel = mats.steel, dark = mats.dark;
  const pr = k => { const [a, b] = TEETH[k]; return [C * a / (a + b), C * b / (a + b)]; };
  part('input'); part('lay'); part('output'); part('gears'); part('dogs'); part('sleeves'); part('rings'); part('forks'); part('case'); part('path');
  const inS = spinner('input'), layS = spinner('lay'), outS = spinner('output');
  // ---- input shaft: splined end, then the driving gear with fifth's dog teeth on its face
  const dogs = (x, parent, s, mat) => { add('dogs', gear({z: 36, r: .47, w: .09, bore: .3, x, web: 0}), mat, {parent}); add('dogs', lathe([[.3, x - s * .1], [.4, x + s * .045], [.34, x + s * .2], [.3, x + s * .2]], 64), mat, {parent}); };
  { const m = steel(), [a] = pr('drive'); add('input', cyl(.17, 1.5, -3.25), m, {parent: inS}); add('input', gear({z: 20, r: .2, w: .5, bore: .05, x: -3.75, web: 0}), m, {parent: inS}); add('input', gear({z: 25, r: a, w: W, bore: .17, twist: SLANT / a * W, x: X.drive}), m, {parent: inS}); const d = spinner('dogs'); model.inDog = d; dogs(X.drive + W / 2 + .05, d, 1, steel()); }
  // ---- layshaft: one solid piece
  { const m = mats.iron(); add('lay', cyl(.2, 5.5, -.1, -C), m, {parent: undefined}).removeFromParent(); layS.position.y = -C; add('lay', cyl(.2, 5.5, -.1), m, {parent: layS}); for (const k of ['drive', 6, 4, 3, 2, 1]) { const [, b] = pr(k); add('lay', gear({z: TEETH[k][1], r: b, w: W, bore: .19, twist: -SLANT / b * W, x: X[k]}), m, {parent: layS}); } }
  // ---- output shaft with splined hubs; its gears spin freely on it
  { const m = steel(); add('output', cyl(.2, 5.3, .95), m, {parent: outS}); add('output', gear({z: 24, r: .24, w: .6, bore: .05, x: 3.45, web: 0}), m, {parent: outS}); add('output', cyl(.5, .14, 3.2, 0, 0, 'x', 6), dark(), {parent: outS}); for (const k in SX) add('output', gear({z: 36, r: .43, w: .22, bore: .19, x: SX[k], web: 0}), m, {parent: outS}); }
  const free = {}, S1 = {6: -1, 4: 1, 3: -1, 2: 1, 1: -1}; // which side the dog teeth are on
  for (const k of [6, 4, 3, 2, 1]) { const g = free[k] = spinner('gears'), gd = spinner('dogs'), m = mats.alu(), [a] = pr(k); g.userData.mat = m; g.userData.dog = gd; add('gears', gear({z: TEETH[k][0], r: a, w: W, bore: .21, twist: SLANT / a * W, x: X[k]}), m, {parent: g}); add('gears', ring(.2, .27, X[k] - W / 2 - .03, X[k] + W / 2 + .03, 40), mats.brass(), {parent: g}); dogs(X[k] + S1[k] * (W / 2 + .05), gd, S1[k], steel()); }
  // ---- sleeves, with the brass rings either side
  const sleeve = {}, rings = {}; for (const k in SX) { const s = sleeve[k] = spinner('sleeves'), m = dark(); add('sleeves', ring(.5, .6, -.13, .13), m, {parent: s}); for (const x of [-.1, .1]) add('sleeves', ring(.58, .7, x - .035, x + .035), m, {parent: s}); add('sleeves', gear({z: 36, r: .53, w: .24, bore: .49, web: 0}), m, {parent: s}); const r = rings[k] = spinner('rings'); for (const x of [-.19, .19]) add('rings', gear({z: 36, r: .455, w: .05, bore: .36, x, web: 0}), mats.brass(), {parent: r}); s.position.x = r.position.x = SX[k]; }
  // ---- forks on rails, and the lever that moves them
  const fork = {}; Object.keys(SX).forEach((k, i) => { const f = fork[k] = spinner('forks'), m = mats.brass(), z = (i - 1) * .24; const a = new T.Shape(); a.absarc(0, 0, .8, -.15, PI + .15); a.absarc(0, 0, .625, PI + .15, -.15, true); add('forks', new T.ExtrudeGeometry(a, {depth: .09, bevelEnabled: false, curveSegments: 36}).translate(0, 0, -.045).rotateY(PI / 2), m, {parent: f}); add('forks', box(.14, .55, .16, 0, 1.0, z * .6), m, {parent: f}); add('forks', cyl(.055, 5.0 - SX[k], (2.9 - SX[k]) / 2 + .1, 1.28, z), steel(), {parent: f}); f.position.x = SX[k]; });
  const lever = spinner('forks'); lever.position.set(3.1, 1.28, 0); add('forks', cyl(.05, 1.3, 0, .62, 0, 'y'), steel(), {parent: lever}); add('forks', new T.SphereGeometry(.17, 32, 24).translate(0, 1.36, 0), mats.black(), {parent: lever}); add('forks', new T.SphereGeometry(.11, 24, 16), steel(), {parent: lever});
  // ---- casing, front half cut away
  { const m = mats.alu(), s = new T.Shape(), hole = new T.Path(), P = [[-1.15, -.2], [-1.0, -2.45], [-.6, -2.8], [.6, -2.8], [1.0, -2.45], [1.15, -.2], [1.0, .85], [.6, 1.2], [-.6, 1.2], [-1.0, .85]]; P.forEach((p, i) => i ? s.lineTo(...p) : s.moveTo(...p)); s.closePath(); const Q = P.map(([x, y]) => [x * .92, (y + .8) * .94 - .8]).reverse(); Q.forEach((p, i) => i ? hole.lineTo(...p) : hole.moveTo(...p)); hole.closePath(); s.holes.push(hole);
    const shell = new T.ExtrudeGeometry(s, {depth: 5.5, bevelEnabled: false}).rotateY(PI / 2).translate(-2.85, 0, 0); m.side = T.DoubleSide; add('case', shell, m, {cut: '#d9dfe4'}); for (const x of [-2.85, 2.6]) { const e = new T.Shape(); P.forEach((p, i) => i ? e.lineTo(...p) : e.moveTo(...p)); e.closePath(); for (const [y, r] of [[0, .3], [-C, .3]]) { const h = new T.Path(); h.absarc(0, y, r, 0, TAU, true); e.holes.push(h); } add('case', new T.ExtrudeGeometry(e, {depth: .12, bevelEnabled: false, curveSegments: 32}).rotateY(PI / 2).translate(x, 0, 0), m, {cut: '#d9dfe4'}); }
    for (const [y, x] of [[0, -2.8], [0, 2.66], [-C, -2.8], [-C, 2.66]]) { add('case', ring(.2, .32, x - .08, x + .08), steel(), {cut: '#eef1f3'}); } }
  // ---- the route the power takes, drawn on top in orange
  const routes = {}; for (const g of [1, 2, 3, 4, 5, 6]) { const [a] = pr('drive'), x0 = X.drive, x1 = X[g], p = g === 5 ? [[-4, 0], [3.8, 0]] : [[-4, 0], [x0, 0], [x0, -C], [x1, -C], [x1, 0], [3.8, 0]], path = new T.CurvePath(); for (let i = 1; i < p.length; i++) path.add(new T.LineCurve3(new T.Vector3(...p[i - 1], 0), new T.Vector3(...p[i], 0))); const m = mats.glow('#ff7a00'), geo = new T.TubeGeometry(path, 400, .055, 10); const mesh = add('path', geo, m, {plain: 1}); mesh.renderOrder = 9; routes[g] = mesh; }
  const engaged = () => S.s12 > .6 ? 1 : S.s12 < -.6 ? 2 : S.s34 > .6 ? 3 : S.s34 < -.6 ? 4 : S.s56 < -.6 ? 5 : S.s56 > .6 ? 6 : 0;
  model.engaged = engaged; model.ratio = () => gearRatio(engaged());
  model.speeds = () => { const lay = -TEETH.drive[0] / TEETH.drive[1], o = {input: 1, lay}; for (const g of [1, 2, 3, 4, 6]) o[g] = -lay * TEETH[g][1] / TEETH[g][0]; o.output = engaged() ? 1 / gearRatio(engaged()) : 0; return o; };
  model.draw = () => { const a = (S.turn + S.jam * Math.sin(S.turn * 9)) * PI / 180, zi = TEETH.drive, lay = -a * zi[0] / zi[1], e = engaged();
    // tooth 0 of the driving gear points down at the layshaft, whose teeth start half a tooth round
    inS.rotation.x = a + PI; model.inDog.rotation.x = a; layS.rotation.x = 0; for (const c of layS.children) c.rotation.x = lay; const order = ['drive', 6, 4, 3, 2, 1]; order.forEach((k, i) => { layS.children[i + 1].rotation.x = lay + PI / TEETH[k][1]; });
    const ang = {}; for (const k of [6, 4, 3, 2, 1]) { ang[k] = -lay * TEETH[k][1] / TEETH[k][0]; free[k].rotation.x = ang[k] + PI; free[k].userData.dog.rotation.x = ang[k]; }
    const out = e === 5 ? a : e ? ang[e] : S.coast ? ang[Math.round(S.coast)] : 0; outS.rotation.x = out; for (const k in SX) { const v = S[k], s = Math.abs(v); sleeve[k].position.x = SX[k] + .2 * v; sleeve[k].rotation.x = out; rings[k].rotation.x = out + .5 * TAU / 36 * Math.sin(Math.min(1, s) * PI); fork[k].position.x = SX[k] + .2 * v; } lever.rotation.z = S.stick * .28;
    for (const g in routes) { const on = +g === e && S.path > .003; routes[g].visible = on; if (on) { const n = routes[g].geometry.index.count; const len = Math.floor(n * Math.min(1, S.path) / 60) * 60; routes[g].geometry.setDrawRange(S.reverse > .5 ? n - len : 0, len); } }
    model.after = () => { const q = S.apart; st.model.G.input.position.x -= 1.5 * q; for (const n of ['lay']) model.G[n].position.y -= .75 * q; for (const n of ['output', 'gears', 'sleeves', 'rings', 'dogs']) model.G[n].position.y += .0 * q; model.inDog.position.x = -1.5 * q; };
    st.paint(); };
  return model;
}
