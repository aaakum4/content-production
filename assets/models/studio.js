// A photo studio for the detailed 3D models (ls2.js, ute79.js). Needs assets/three.js and stage.js.
//   const st = Studio(Stage(host, {...}));   st.sharp(el), st.cast(), st.paintwork('#color') ...: materials
//   st.shoot(samples)   renders one still with soft area light: each sample moves the lights and the camera by a hair,
//                       and the average gives real soft shadows, shading in the corners and smooth edges.
function Studio(st, {floor = 0, size = 8} = {}) {
  const {T, PI, sc, rn, key, rim, S, M} = st;
  // Softboxes: one big one overhead, a strip each side and a low front fill, in a dark room.
  const room = new T.Scene(); room.background = new T.Color('#1b2026');
  const lamp = (w, h, x, y, z, v) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({color: new T.Color(v, v, v * 1.02), side: T.DoubleSide})); m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m); };
  lamp(11, 5, 1, 9, 2, 6); lamp(1.6, 11, -11, 3, 5, 6); lamp(1.6, 11, 11, 4, 3, 5); lamp(12, 1.2, 0, 3, 12, 1.6); lamp(14, 1.6, 0, 5, -12, 5); lamp(30, 30, 0, -8, 0, .2);
  sc.environment = new T.PMREMGenerator(rn).fromScene(room, .02).texture;
  key.shadow.mapSize.set(1536, 1536); Object.assign(key.shadow.camera, {left: -size, right: size, top: size, bottom: -size, near: .5, far: size * 6}); key.shadow.camera.updateProjectionMatrix(); key.shadow.bias = -.0004; key.shadow.normalBias = .012;
  const dome = new T.DirectionalLight(0xdfe9ff, 1.1); dome.castShadow = true; dome.shadow.mapSize.set(1024, 1024); Object.assign(dome.shadow.camera, {left: -size, right: size, top: size, bottom: -size, near: .5, far: size * 6}); dome.shadow.bias = -.0006; dome.shadow.normalBias = .02; sc.add(dome);
  const ground = new T.Mesh(new T.PlaneGeometry(200, 200).rotateX(-PI / 2), new T.ShadowMaterial({opacity: .55})); ground.position.y = floor; ground.receiveShadow = true; sc.add(ground);
  // Backdrop: a soft band of light at floor level that fades upwards.
  const sky = (a, b, c) => { const k = document.createElement('canvas'); k.width = 4; k.height = 512; const x = k.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 512); g.addColorStop(0, a); g.addColorStop(.42, a); g.addColorStop(.53, b); g.addColorStop(.75, c); g.addColorStop(1, c); x.fillStyle = g; x.fillRect(0, 0, 4, 512); const t = new T.CanvasTexture(k); t.colorSpace = T.SRGBColorSpace; return t; };
  const day = sky('#c9d1d7', '#eef1f3', '#dde3e7'), dark = sky('#080b0e', '#1d252d', '#11171c'), dropM = new T.MeshBasicMaterial({map: dark, side: T.BackSide, depthWrite: false, toneMapped: false}), drop = new T.Mesh(new T.SphereGeometry(90, 48, 48), dropM); drop.renderOrder = -10; sc.add(drop);
  // Fine grain for sand-cast metal and textured plastic.
  const grain = (n, soft) => { const c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), d = x.createImageData(n, n); let s = 7; for (let i = 0; i < n * n; i++) { s = s * 16807 % 2147483647; const v = 128 + (s % 1000 / 1000 - .5) * soft; d.data.set([v, v, v, 255], i * 4); } x.putImageData(d, 0, 0); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; return t; };
  const g1 = grain(256, 190), P = (o) => { const m = new T.MeshPhysicalMaterial(o); m.userData.base = m.color.clone(); return m; };
  const rep = (t, r) => { const c = t.clone(); c.repeat.set(r, r); c.needsUpdate = true; return c; };
  const mat = {
    cast: (c = '#a3a8ac') => P({color: c, metalness: .88, roughness: .5, bumpMap: rep(g1, 2.2), bumpScale: .22}),
    machined: (c = '#d3d7da') => P({color: c, metalness: 1, roughness: .2}),
    steel: (c = '#aeb4b9') => P({color: c, metalness: 1, roughness: .3}),
    iron: (c = '#7c7671') => P({color: c, metalness: .7, roughness: .62}),
    bolt: (c = '#9aa0a5') => P({color: c, metalness: 1, roughness: .34}),
    nylon: (c = '#15181b') => P({color: c, metalness: 0, roughness: .48, bumpMap: rep(g1, 3), bumpScale: .08}),
    rubber: (c = '#111417') => P({color: c, metalness: 0, roughness: .86}),
    gold: (c = '#b98a3a') => P({color: c, metalness: 1, roughness: .35}),
    paint: (c, o = {}) => P({color: c, metalness: .15, roughness: .42, clearcoat: 1, clearcoatRoughness: .04, ...o}),
    glass: (c = '#10161a') => P({color: c, metalness: 0, roughness: .03, transparent: true, opacity: .62, clearcoat: 1, clearcoatRoughness: .02}),
    lens: (c = '#eef4f8') => P({color: c, metalness: .1, roughness: .04, transparent: true, opacity: .35, clearcoat: 1}),
    chrome: () => P({color: '#f4f6f8', metalness: .92, roughness: .16, emissive: '#59636b', emissiveIntensity: .16}),
    glow: (c, k = 2) => { const m = P({color: c, emissive: c, emissiveIntensity: k}); return m; },
    plain: (c, r = .7, me = 0) => P({color: c, roughness: r, metalness: me})};
  // A box with rounded edges; a profile pushed along x; a hex bolt.
  const rbox = (w, h, d, r = .04, x = 0, y = 0, z = 0) => { r = Math.min(r, w / 2.01, h / 2.01, d / 2.01); const s = new T.Shape(), a = w / 2 - r, b = h / 2 - r; s.moveTo(-a, -b); s.lineTo(a, -b); s.lineTo(a, b); s.lineTo(-a, b); s.closePath(); const g = new T.ExtrudeGeometry(s, {depth: d - 2 * r, bevelEnabled: true, bevelSize: r, bevelThickness: r, bevelSegments: 3, curveSegments: 4}); return g.translate(x, y, z - d / 2 + r); };
  const shape = (pts, holes = []) => { const s = new T.Shape(); pts.forEach((p, i) => i ? p.length > 2 ? s.quadraticCurveTo(...p) : s.lineTo(...p) : s.moveTo(...p)); s.closePath(); holes.forEach(h => s.holes.push(h)); return s; };
  const circle = (x, y, r) => { const p = new T.Path(); p.absarc(x, y, r, 0, PI * 2, true); return p; };
  // Profile given as [z, y], pushed from x0 to x1.
  const along = (pts, x0, x1, bevel = .03, holes = [], seg = 12) => new T.ExtrudeGeometry(pts.isShape || pts.curves ? pts : shape(pts, holes), {depth: x1 - x0 - 2 * bevel, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3, curveSegments: seg}).rotateY(-PI / 2).translate(x1 - bevel, 0, 0);
  const hex = (r = .065, h = .06) => { const g = new T.CylinderGeometry(r, r, h, 6).translate(0, h / 2, 0); return g; };
  const merge = list => { const L = list.map(g => g.index ? g.toNonIndexed() : g), n = L.reduce((a, g) => a + g.attributes.position.count, 0), pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2); let k = 0; for (const g of L) { pos.set(g.attributes.position.array, k * 3); nor.set(g.attributes.normal.array, k * 3); if (g.attributes.uv) uv.set(g.attributes.uv.array, k * 2); k += g.attributes.position.count; } const o = new T.BufferGeometry(); o.setAttribute('position', new T.BufferAttribute(pos, 3)); o.setAttribute('normal', new T.BufferAttribute(nor, 3)); o.setAttribute('uv', new T.BufferAttribute(uv, 2)); return o; };
  const at = (g, x, y, z, rx = 0, ry = 0, rz = 0) => { const c = g.clone(); if (rx) c.rotateX(rx); if (ry) c.rotateY(ry); if (rz) c.rotateZ(rz); return c.translate(x, y, z); };
  const ghost = {}; // part: 0 to 1, how see-through
  st.model.ghost = ghost; const was = st.model.after;
  st.model.after = () => { if (was) was(); dropM.map = S.night > .5 ? dark : day; drop.visible = ground.visible = !S.matte; drop.position.copy(st.cam.position); drop.position.y = Math.max(0, st.cam.position.y * .2); ground.material.opacity = S.night > .5 ? .75 : ground.material.userData.soft ? .2 : .38; for (const n of st.model.parts) { const k = ghost[n] || 0; for (const m of st.model.G[n].userData.m) { if (m.userData.op === undefined) { m.userData.op = m.opacity; m.userData.tr = m.transparent; m.userData.dw = m.depthWrite; } m.opacity = m.userData.op * (1 - k * .88); const tr = m.userData.tr || k > .01; if (tr !== m.transparent) { m.transparent = tr; m.needsUpdate = true; } m.depthWrite = k > .3 ? false : m.userData.dw; } st.model.G[n].traverse(o => { if (o.isMesh) o.castShadow = k < .3 && !o.userData.noShadow; }); } };
  function shoot(samples = 16, W = 1280, H = 720, seed = 3) {
    S.frame = S.page || (W < H ? [1080, 1920] : [1920, 1080]); rn.setSize(W, H, false); const gl = rn.getContext(), buf = new Uint8Array(W * H * 4), sum = new Float32Array(W * H * 3); let s = seed; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647, ox = S.ox, oy = S.oy, kp = S.key || [size * .5, size * 1.5, size * 1.1];
    for (let i = 0; i < samples; i++) { key.position.set(kp[0] + (rnd() - .5) * size * .55, kp[1], kp[2] + (rnd() - .5) * size * .7); const a = (i + rnd()) / samples * PI * 2 * 1.618 * 5, h = .28 + .72 * ((i + .5) / samples); dome.position.set(Math.cos(a) * size * 2 * Math.sqrt(1 - h * h), size * 2 * h, Math.sin(a) * size * 2 * Math.sqrt(1 - h * h)); S.ox = ox + rnd() - .5; S.oy = oy + rnd() - .5; st.paint(); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf); for (let p = 0, q = 0; p < buf.length; p += 4, q += 3) { sum[q] += buf[p]; sum[q + 1] += buf[p + 1]; sum[q + 2] += buf[p + 2]; } }
    S.ox = ox; S.oy = oy; const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'), d = x.createImageData(W, H); for (let y = 0; y < H; y++) for (let i = 0; i < W; i++) { const q = ((H - 1 - y) * W + i) * 3, o = (y * W + i) * 4; for (let k = 0; k < 3; k++) d.data[o + k] = sum[q + k] / samples + .5; d.data[o + 3] = 255; } x.putImageData(d, 0, 0); return c; }
  // one quick frame for video: fixed lamps, no averaging
  const one = () => { const kp = S.key || [size * .5, size * 1.5, size * 1.1]; key.position.set(...kp); dome.position.set(-size * 1.3, size * 1.7, size * .5); dome.castShadow = false; key.shadow.intensity = S.night > .5 ? 1 : .8; ground.material.userData.soft = 1; st.paint(); };
  return Object.assign(st, {one, mat, rbox, shape, circle, along, hex, merge, at, ghost, shoot, dome, ground});
}
