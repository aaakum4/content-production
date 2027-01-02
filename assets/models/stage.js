// The shared 3D stage for the driveline models: camera, light, blue highlights, labels and real gear teeth.
// Used by gearbox.js, joint.js, diff.js and tyre.js. Needs assets/three.js.
//   model.S       numbers to animate: az, el, size, tx, ty, tz, ox, night, cut, side, plus the model's own
//   model.look    {part: 0 to 1} blue "look here"          model.away  {part: 0 to 1} moved off and hidden
//   model.label   {part: 0 to 1} its label                 model.VIEW  camera positions by name
//   model.draw(t) places every part from S and paints one frame
const TAU = Math.PI * 2;
function Stage(host, {S: extra = {}, VIEW: views = {}, LABELS = {}, from = {}}) {
  const T = THREE, PI = Math.PI, el = (tag, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; return host.appendChild(e); };
  const canvas = el('canvas'); canvas.width = 1920; canvas.height = 1080;
  const rn = new T.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true}); rn.setSize(1920, 1080, false);
  rn.localClippingEnabled = true; rn.toneMapping = T.ACESFilmicToneMapping; rn.shadowMap.enabled = true; rn.shadowMap.type = T.PCFSoftShadowMap;
  const sc = new T.Scene(), LIGHT = new T.Color('#dfe5e9'), DARK = new T.Color('#0e1216'); sc.background = LIGHT.clone();
  sc.environment = new T.PMREMGenerator(rn).fromScene(new T.RoomEnvironment(), .03).texture;
  const cam = new T.PerspectiveCamera(29, 16 / 9, .1, 200);
  const key = new T.DirectionalLight(0xfff4e6, 3); key.position.set(3, 8, 8); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0006; key.shadow.normalBias = .02;
  Object.assign(key.shadow.camera, {left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 24}); sc.add(key);
  const rim = new T.DirectionalLight(0x9fc0ff, 2); rim.position.set(-6, 4, -7); sc.add(rim);
  const cut = [new T.Plane(new T.Vector3(0, 0, -1), 0)]; // the front half is cut away as S.cut goes from 0 to 1
  const M = (color, metalness, roughness, o = {}) => { const m = new T.MeshStandardMaterial({color, metalness, roughness, ...o}); m.userData.base = m.color.clone(); return m; };
  const mats = {iron: () => M('#767d84', .75, .62), alu: () => M('#c3c9ce', .85, .42), steel: () => M('#b4bac0', 1, .3), dark: () => M('#3b4248', .8, .5), black: () => M('#1d2226', .1, .7), brass: () => M('#c58f3f', 1, .32), rubber: () => M('#1b1f23', 0, .85), glow: color => { const m = new T.MeshBasicMaterial({color, transparent: true, depthTest: false, toneMapped: false}); m.userData.base = m.color.clone(); return m; }};
  const G = {}, away = {}, look = {}, parts = [];
  const part = name => { if (!G[name]) { const g = G[name] = new T.Group(); g.userData.m = []; sc.add(g); away[name] = 0; look[name] = 0; parts.push(name); } return G[name]; };
  function add(name, geo, mat, o = {}) { const g = part(name); if (!g.userData.m.includes(mat)) g.userData.m.push(mat); const m = new T.Mesh(geo, mat); m.castShadow = m.receiveShadow = !o.plain; (o.parent || g).add(m);
    if (o.cut) { mat.clippingPlanes = cut; mat.clipShadows = true; const c = new T.MeshBasicMaterial({color: o.cut, side: T.BackSide, clippingPlanes: cut}); c.userData.base = c.color.clone(); g.userData.m.push(c); (o.parent || g).add(new T.Mesh(geo, c)); }
    return m; }
  const spinner = (name, parent) => { const g = new T.Group(); (parent || part(name)).add(g); return g; };
  // ---- shapes. Everything round runs along x unless told otherwise.
  const cyl = (r, h, x = 0, y = 0, z = 0, axis = 'x', seg = 48, r2 = r) => { const g = new T.CylinderGeometry(r2, r, h, seg); if (axis === 'x') g.rotateZ(-PI / 2); if (axis === 'z') g.rotateX(PI / 2); return g.translate(x, y, z); };
  const box = (w, h, d, x = 0, y = 0, z = 0) => new T.BoxGeometry(w, h, d).translate(x, y, z);
  const lathe = (points, seg = 96) => new T.LatheGeometry(points.concat([points[0]]).map(p => new T.Vector2(p[0], p[1])), seg).rotateZ(-PI / 2); // [radius, x]
  const ring = (inner, outer, x0, x1, seg = 72) => lathe([[inner, x0], [outer, x0], [outer, x1], [inner, x1]], seg);
  const tube = (points, r, seg = 40, round = 16) => new T.TubeGeometry(new T.CatmullRomCurve3(points.map(p => new T.Vector3(...p))), seg, r, round);
  // ---- gear teeth with the real curve (an involute, 20 degrees), so that pairs touch without cutting into each other
  const inv = a => Math.tan(a) - a;
  function toothProfile(z, rp, m) { const rb = rp * Math.cos(PI / 9), ra = rp + m * .95, rr = rp - m * 1.18, half = r => PI / (2 * z) * .97 + inv(PI / 9) - inv(Math.acos(Math.min(1, rb / r))), pts = [];
    for (let i = 0; i < z; i++) { const c = i / z * TAU, low = Math.max(rb * 1.002, rr), hs = half(low); pts.push([c - Math.min(hs * 1.12, PI / z * .98), rr]); for (const k of [0, .33, .66, 1]) { const r = low + (ra - low) * k; pts.push([c - half(r), r]); } for (const k of [1, .66, .33, 0]) { const r = low + (ra - low) * k; pts.push([c + half(r), r]); } pts.push([c + Math.min(hs * 1.12, PI / z * .98), rr]); }
    return pts; } // [angle, radius], tooth 0 points along +y
  // gear({z teeth, r pitch radius, w width, bore, twist: slant in radians over the width})
  function gear({z, r, w, bore = r * .4, twist = 0, x = 0, web = 1}) { const m = 2 * r / z, p = toothProfile(z, r, m), n = p.length, L = Math.abs(twist) > .001 ? (Math.abs(twist) > .6 ? 10 : 5) : 1, pos = [], P = (a, q, X) => [X, q * Math.cos(a), q * Math.sin(a)], quad = (a, b, c, d) => pos.push(...a, ...b, ...c, ...a, ...c, ...d);
    for (let j = 0; j < L; j++) { const x0 = -w / 2 + w * j / L, x1 = -w / 2 + w * (j + 1) / L, t0 = twist * (j / L - .5), t1 = twist * ((j + 1) / L - .5); for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % n], bA = b[0] + (i === n - 1 ? TAU : 0); quad(P(a[0] + t0, a[1], x + x0), P(bA + t0, b[1], x + x0), P(bA + t1, b[1], x + x1), P(a[0] + t1, a[1], x + x1)); } }
    const rim = Math.max(bore, r - m * 2.6), dish = web * w * .16; for (const s of [-1, 1]) { const X = x + s * w / 2, Xd = X - s * dish, t = twist * s / 2; for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % n], A = a[0] + t, B = b[0] + t + (i === n - 1 ? TAU : 0), face = (r0, x0, r1, x1) => { const q = [P(A, r0, x0), P(A, r1, x1), P(B, r1, x1), P(B, r0, x0)]; s > 0 ? quad(...q) : quad(q[3], q[2], q[1], q[0]); }; { const q = [P(A, rim, X), P(A, a[1], X), P(B, b[1], X), P(B, rim, X)]; s > 0 ? quad(...q) : quad(q[3], q[2], q[1], q[0]); } const hub = bore + (rim - bore) * .32; if (rim > bore + .02) { face(hub, Xd, rim - .01, Xd); face(rim - .01, Xd, rim, X); face(bore, X, hub - .01, X); face(hub - .01, X, hub, Xd); } } }
    for (let i = 0; i < 48; i++) { const a = i / 48 * TAU, b = (i + 1) / 48 * TAU; quad(P(a, bore, x + w / 2), P(b, bore, x + w / 2), P(b, bore, x - w / 2), P(a, bore, x - w / 2)); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.computeVertexNormals(); return g; }
  // ---- numbers to animate
  const view = (x, y, z, tx = 0, ty = 0, tz = 0, size) => { const a = x - tx, b = y - ty, c = z - tz, d = Math.hypot(a, b, c); return {az: Math.atan2(a, c), el: Math.asin(b / d), size: size || 2 * d * Math.tan(29 * PI / 360), tx, ty, tz, fov: 29, ox: -150, side: 0}; };
  const VIEW = views(view), S = {fov: 29, oy: 0, cut: 0, night: 1, turn: 0, ...VIEW.home, ...extra};
  // ---- labels: words, the point they name, where the words sit; the second pair is for the flat side view
  const NS = 'http://www.w3.org/2000/svg', svg = host.appendChild(document.createElementNS(NS, 'svg')); svg.setAttribute('class', 'lines'); svg.setAttribute('viewBox', '0 0 1920 1080');
  const label = {}, tags = {}, v3 = new T.Vector3(), BLUE = new T.Color('#1f55ff'), ink = new T.Color('#15191d'), pale = new T.Color('#f4f7f9');
  for (const k in LABELS) { label[k] = 0; const l = svg.appendChild(document.createElementNS(NS, 'line')), c = svg.appendChild(document.createElementNS(NS, 'circle')), e = el('div', 'tag'); c.setAttribute('r', 7); e.textContent = LABELS[k][0]; tags[k] = {l, c, e}; }
  const model = {S, VIEW, G, away, look, label, LABELS, parts, only: (...names) => { for (const n of parts) away[n] = names.includes(n) ? 0 : 1; }};
  function paint() { cut[0].constant = (1 - S.cut) * 6;
    for (const n of parts) { const g = G[n], k = away[n], e = k * k, f = from[n] || [0, -5, 0]; g.position.set(f[0] * e, f[1] * e, f[2] * e); g.visible = k < .995; const b = look[n]; for (const m of g.userData.m) { m.color.copy(m.userData.base).lerp(BLUE, b * .82); if (m.isMeshStandardMaterial) m.emissive.copy(BLUE).multiplyScalar(b * .16); } }
    if (model.after) model.after();
    if (S.matte) sc.background.set(S.matte === 1 ? '#000000' : '#ffffff'); else sc.background.copy(LIGHT).lerp(DARK, S.night); sc.environmentIntensity = 1 - .5 * S.night; key.intensity = 3 - .8 * S.night; rim.intensity = (2 + 4 * S.night) * (S.rim ?? 1); host.style.setProperty('--c', '#' + (S.night > .5 ? pale : ink).getHexString());
    const d = S.size / 2 / Math.tan(S.fov * PI / 360); cam.fov = S.fov; const [vw, vh] = S.frame || [1920, 1080]; cam.setViewOffset(vw, vh, S.ox, S.oy, vw, vh); cam.position.set(S.tx + d * Math.cos(S.el) * Math.sin(S.az), S.ty + d * Math.sin(S.el), S.tz + d * Math.cos(S.el) * Math.cos(S.az)); cam.lookAt(S.tx, S.ty, S.tz); cam.updateMatrixWorld(); rn.render(sc, cam);
    for (const k in LABELS) { const {l, c, e} = tags[k], o = label[k], L = LABELS[k]; l.style.opacity = c.style.opacity = e.style.opacity = o; if (!o) continue; const flat = S.side > .5 && L[3]; v3.set(...(flat ? L[3] : model.point && model.point(k) || L[1])).project(cam); const px = (v3.x + 1) * 960, py = (1 - v3.y) * 540, [dx, dy] = flat ? L[4] : L[2], x = flat ? px + (dx - px) * o : px + dx * o, y = flat ? py + (dy - py) * o : py + dy * o, up = flat ? dy < py : dy < 0; for (const [n, z] of [['x1', px], ['y1', py], ['x2', x], ['y2', y]]) l.setAttribute(n, z); c.setAttribute('cx', px); c.setAttribute('cy', py); e.style.transform = `translate(${x}px,${y + (up ? -10 : 10)}px) translate(-50%,${up ? '-100%' : '0'})`; } }
  return {T, PI, sc, cam, cut, mats, M, part, add, spinner, cyl, box, lathe, ring, tube, gear, model, S, paint, rn, key, rim, canvas};
}
