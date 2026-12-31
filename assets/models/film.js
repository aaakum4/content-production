// Plays a scene as a list of shots, one per paragraph of the script. Everything on screen is worked out
// from the time and the spoken words, so a re-voiced script moves the pictures by itself.
//
//   Film(OPENS, [shot, shot, ...]);     OPENS holds the first words of each paragraph
//
// Every shot can have:
//   title, small      words at the top left       say: [{t, s, at, to}]  more words, timed to phrases
//   mark              {heat: 'phrase'} lights a marker (heat, pressure, speed, friction)
//   count             {at, to, from, unit, label, dur, fmt} a number that climbs
//   live              {f: (model, d) => text, label} a number read from the model on every frame
//   over(d, model)    SVG drawn on top of a 3D shot, with the same d as draw
//   go                {'phrase': {name: value}} changes on a word. A number of seconds works too.
// and one picture:
//   engine: 'block'   parts from PARTS, view: 'home', cut, fire, water, night, spin ... (engine.js)
//   cylinder: {...}   numbers for cylinder.js, with turn (degrees) and rate (degrees a second)
//   car: {...}        numbers for car.js
//   gearbox, joint, balljoint, diff, tyre: {...}   numbers for that model (gearbox.js, joint.js, diff.js, tyre.js),
//                     with view, look, label, hide: 'case forks', spin (degrees a second) and roll rate (diff)
//   clip: 'assets/media/file.mp4'   footage, from: seconds into the file, rate: speed. The builder cuts it into pictures
//   photo: 'assets/media/file.jpg' slow zoom, pos: '50% 40%'
//   draw(d)           returns SVG for a 1920 x 1080 page. d.t = seconds into the shot, d.k('phrase', 1)
//                     = 0 to 1 over 1 second from that word, d.T = scene time, d.p = 0 to 1 over the shot
// In go, 'look.crank', 'label.crank' and 'away.crank' reach the engine's highlights, labels and parts.
const PARTS = {block: ['block'], bottom: ['block', 'bearings', 'crank'], bottomend: ['block', 'bearings', 'crank', 'rods', 'pistons'], crank: ['crank'], rodsonly: ['crank', 'rods'], pistonsonly: ['pistons'], rotating: ['crank', 'rods', 'pistons', 'bearings'], valvesonly: ['valves', 'springs'], camsonly: ['cams', 'valves', 'springs']};
PARTS.shortblock = [...PARTS.bottomend, 'pan', 'pump', 'jets']; PARTS.gasketed = [...PARTS.shortblock, 'gasket']; PARTS.midway = [...PARTS.gasketed, 'head']; PARTS.boltsonly = [...PARTS.midway, 'bolts'];
PARTS.valved = [...PARTS.boltsonly, 'valves', 'springs']; PARTS.longblock = [...PARTS.valved, 'cams', 'belt', 'plugs', 'coils', 'damper', 'flywheel']; PARTS.breathing = [...PARTS.longblock, 'cover', 'intake', 'throttle', 'rail', 'injectors', 'filter'];
PARTS.full = [...PARTS.breathing, 'exhaust', 'turbos', 'drive', 'starter'];
const INK = '#15191d', PALE = '#f4f7f9', PAPER = '#eef1f3', NIGHT = '#0e1216', FOCUS = '#1b4dff', HEAT = '#ff7a00', STEEL = '#98a3ac', DARKSTEEL = '#4c565f';
const clamp01 = v => Math.max(0, Math.min(1, v)), smooth = v => { v = clamp01(v); return v * v * (3 - 2 * v); }, mixn = (a, b, k) => a + (b - a) * k;
const blend = (a, b, k) => { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), A = p(a), B = p(b); return '#' + A.map((v, i) => Math.round(mixn(v, B[i], clamp01(k))).toString(16).padStart(2, '0')).join(''); };
function Film(OPENS, shots, options = {}) {
  const scene = document.querySelector('#scene'), layer = (cls = 'full') => { const e = document.createElement('div'); e.className = cls; e.style.opacity = 0; return scene.appendChild(e); };
  if (OPENS.length !== shots.length) throw new Error(`${SCENE.name}: ${OPENS.length} paragraphs but ${shots.length} shots`);
  const said = SCENE.words.map(w => plain(w.word).join('')), find = (phrase, from = 0, nth = 1) => { const want = plain(phrase); for (let i = from; i <= said.length - want.length; i++) if (want.every((w, k) => said[i + k] === w) && --nth === 0) return [i, i + want.length - 1]; throw new Error(`"${phrase}" is not spoken in ${SCENE.name} after word ${from}`); };
  const first = OPENS.map(([p, n]) => find(p, 0, n)[0]), begin = first.map((w, i) => i ? Math.max(0, SCENE.words[w].start - .25) : 0), end = begin.map((_, i) => begin[i + 1] ?? SCENE.duration + 1);
  const when = (i, x) => typeof x === 'number' ? begin[i] + x : x.startsWith('after:') ? SCENE.words[find(x.slice(6), first[i])[1]].end : SCENE.words[find(x, first[i])[0]].start;
  const RIGS = {gearbox: typeof Gearbox !== 'undefined' && Gearbox, joint: typeof Joint !== 'undefined' && Joint, balljoint: typeof BallJoint !== 'undefined' && BallJoint, diff: typeof Diff !== 'undefined' && Diff, tyre: typeof Tyre !== 'undefined' && Tyre}, rigs = {};
  const uses = k => shots.some(s => s[k] !== undefined), kinds = ['engine', 'cylinder', 'car', 'photo', 'clip', 'draw', ...Object.keys(RIGS)], kind = s => kinds.find(k => s[k] !== undefined);
  shots.forEach((s, i) => { if (!kind(s)) throw new Error(`${SCENE.name}: shot ${i + 1} has no picture`); });
  // --- the pictures
  const stage = {}; let engine, cylinder, car;
  if (uses('engine')) { stage.engine = layer(); engine = Engine(stage.engine, {duration: .1}); }
  if (uses('cylinder')) { stage.cylinder = layer(); cylinder = Cylinder(stage.cylinder); }
  if (uses('car')) { stage.car = layer(); car = Car(stage.car, {duration: SCENE.duration, engineRpm: () => 900, speedKmh: options.speed || (() => 0)}); }
  for (const k in RIGS) if (uses(k)) { stage[k] = layer(); rigs[k] = RIGS[k](stage[k]); }
  const rigBase = {}; for (const k in rigs) rigBase[k] = {S: {...rigs[k].S}, away: {...rigs[k].away}};
  shots.forEach((s, i) => { if (s.clip) { s.layer = layer('photo'); if (s.shade === 0) s.layer.classList.add('clear'); s.canvas = s.layer.appendChild(document.createElement('canvas')); s.canvas.width = 1920; s.canvas.height = 1080; const info = SCENE.clips[s.clip.replace('assets/media/', '')], long = end[i] - begin[i] + .4, n = Math.max(1, Math.min(info.count - Math.floor((s.from || 0) * info.fps), Math.ceil(long * (s.rate || 1) * info.fps))); s.frames = Array.from({length: n}, (_, f) => { const m = new Image(); m.src = `${s.clip}.frames/${String(Math.floor((s.from || 0) * info.fps) + f + 1).padStart(5, '0')}.jpg`; return m; }); s.fps = info.fps; } else if (s.photo) { const e = s.layer = layer('photo'); e.innerHTML = `<img src="${s.photo}" alt="" style="object-position:${s.pos || '50% 50%'}">`; if (s.shade === 0) e.classList.add('clear'); } else if (s.draw) { s.layer = layer(); s.layer.innerHTML = '<svg class="full" viewBox="0 0 1920 1080" stroke-linejoin="round" stroke-linecap="round" font-family="Archivo"></svg>'; s.svg = s.layer.firstChild; } else s.layer = stage[kind(s)]; });
  // --- numbers that change: a start value, then [time, seconds, new value]
  const tracks = shots.map(() => ({})), GONE = 1, engineBase = engine && {...engine.S, ...engine.VIEW.home, night: 1}, cylBase = cylinder && {...cylinder.S}, carBase = car && {...car.S};
  const skip = new Set(['title', 'small', 'say', 'mark', 'count', 'go', 'engine', 'cylinder', 'car', 'photo', 'draw', 'view', 'layer', 'svg', 'pos', 'spin', 'drift', 'day', 'show', 'shade', 'look', 'label', 'zoom', 'cutTo', 'bg', 'side', 'enter', 'origin', 'titleAt', 'clip', 'from', 'rate', 'hide', 'rollRate', 'canvas', 'frames', 'fps', 'live', 'over', ...Object.keys(RIGS)]);
  const at0 = (track, t) => { let v = track.from; for (const [when, long, to] of track.keys) { if (t <= when) break; v = mixn(v, to, smooth((t - when) / long)); } return v; };
  const list = x => !x ? [] : Array.isArray(x) ? x : x.split(' ');
  function goals(s) { // where every number should be when the shot starts
    const g = {};
    if (s.engine !== undefined) { Object.assign(g, engineBase, engine.VIEW[s.view || 'home'], ['longblock', 'breathing', 'full'].includes(s.engine) && (s.view || 'home') === 'home' ? {size: 8.2} : {}, {side: 0, tz: engine.VIEW[s.view || 'home'].tz || 0, ox: -230, oy: 0, cut: 0, fire: 0, water: 0, warm: 0, foot: .1}, s.view === 'side' ? {ox: 0, side: 1} : {}); g.night = s.day ? 0 : 1; const parts = PARTS[s.engine] || s.engine.split(' '); for (const p of engine.parts) { g['away.' + p] = (parts.includes(p) || (p === 'deck' && parts.includes('block'))) && !list(s.enter).includes(p) ? 0 : GONE; g['look.' + p] = list(s.look).includes(p) ? 1 : 0; } for (const p in engine.label) g['label.' + p] = list(s.label).includes(p) ? 1 : 0; }
    if (s.cylinder) { const c = {...s.cylinder}; Object.assign(g, cylBase); if (c.bare) Object.assign(g, {head: 0, valves: 0, cams: 0, plug: 0, water: 0, y: -115, size: 360}); g.night = s.day ? 0 : 1; for (const p in cylinder.look) g['look.' + p] = list(s.look).includes(p) ? 1 : 0; for (const k in c) if (k in cylBase) g[k] = c[k]; if (c.x === undefined) g.x = -g.size * .27; }
    if (s.car) Object.assign(g, carBase, s.car);
    const rk = Object.keys(rigs).find(k => s[k] !== undefined); if (rk) { const m = rigs[rk], b = rigBase[rk]; if (!m.VIEW[s.view || 'home']) throw new Error(`${SCENE.name}: no view "${s.view}" in ${rk}`); Object.assign(g, b.S, {cut: 1, night: s.day ? 0 : 1}, m.VIEW[s.view || 'home'], s[rk]); for (const p of [...list(s.look), ...list(s.hide), ...list(s.show)]) if (!m.parts.includes(p)) throw new Error(`${SCENE.name}: no part "${p}" in ${rk}`); for (const p of m.parts) { g['away.' + p] = list(s.show).includes(p) ? 0 : list(s.hide).includes(p) ? 1 : b.away[p]; g['look.' + p] = list(s.look).includes(p) ? 1 : 0; } for (const p in m.label) g['label.' + p] = list(s.label).includes(p) ? 1 : 0; }
    for (const k in s) if (!skip.has(k) && k in g) g[k] = s[k];
    return g; }
  shots.forEach((s, i) => { const tr = tracks[i], k = kind(s), g = goals(s), p = i ? shots[i - 1] : null, joined = p && kind(p) === k && !s.cutTo && ['engine', 'cylinder', 'car', ...Object.keys(rigs)].includes(k) && !!p.day === !!s.day;
    for (const n in g) { if (typeof g[n] !== 'number') { tr[n] = {fixed: g[n]}; continue; } const target = g[n]; let from = target; if (joined && tracks[i - 1][n] && n !== 'turn') from = at0(tracks[i - 1][n], begin[i]); tr[n] = {from, keys: from !== target ? [[begin[i], n === 'side' ? .01 : /^(look|label)/.test(n) ? .3 : /^away/.test(n) ? 1.1 : 1.5, target]] : []}; }
    for (const w in s.go || {}) { const time = when(i, isNaN(w) ? w : Number(w)); for (let n in s.go[w]) { const v = s.go[w][n], long = s.go[w].dur; if (n === 'dur') continue; if (n === 'view') { for (const [a, b] of Object.entries((rigs[k] || engine).VIEW[v])) if (tr[a] && tr[a].keys) tr[a].keys.push([time, long || 1.6, b]); continue; } if (n === 'add' || n === 'drop') { for (const q of list(v)) tr['away.' + q].keys.push([time, long || 1.1, n === 'add' ? 0 : 1]); continue; } if (n === 'look' || n === 'label') { const src = rigs[k] || engine, names = k !== 'cylinder' ? (n === 'look' ? src.parts : Object.keys(src.label)) : Object.keys(cylinder.look); for (const q of names) tr[`${n}.${q}`].keys.push([time, .3, list(v).includes(q) ? 1 : 0]); continue; } if (!tr[n]) throw new Error(`${SCENE.name} shot ${i + 1}: unknown "${n}"`); tr[n].keys.push([time, long || (/^(look|label)/.test(n) ? .35 : .9), v]); } }
    for (const n in tr) if (tr[n].keys) tr[n].keys.sort((a, b) => a[0] - b[0]); });
  // --- the words on top
  const words = [], top = layer(); top.style.opacity = 1; top.style.zIndex = 5;
  const put = (i, html, from, to, cls = 'ask') => { const e = document.createElement('div'); e.className = cls + (cls !== 'chips' && !shots[i].photo && !shots[i].clip ? ' back' : ''); e.innerHTML = html; top.appendChild(e); words.push({e, from, to, i}); return e; };
  const NAMES = {heat: 'Heat', pressure: 'Pressure', speed: 'Speed', friction: 'Friction'}, chips = [];
  shots.forEach((s, i) => { const all = [...(s.title ? [{t: s.title, s: s.small, at: s.titleAt}] : []), ...(s.say || [])]; all.forEach((w, n) => { const from = w.at !== undefined ? when(i, w.at) : begin[i] + .15, next = all[n + 1], to = w.to !== undefined ? when(i, w.to) : next ? when(i, next.at) : end[i]; const e = put(i, w.t + (w.s ? `<small>${w.s}</small>` : ''), from, to); if (w.style) e.style.cssText += w.style; });
    if (s.count) { const c = s.count; c.e = put(i, '<div><b></b><span></span></div>', c.show !== undefined ? when(i, c.show) : c.from !== undefined || c.at === undefined ? begin[i] + .1 : when(i, c.at), end[i], 'readouts'); c.b = c.e.querySelector('b'); c.e.querySelector('span').textContent = c.label || ''; c.start = when(i, c.at || 0); if (c.style) c.e.style.cssText += c.style; }
    if (s.live) { const c = s.live; c.e = put(i, '<div><b></b><span></span></div>', c.show !== undefined ? when(i, c.show) : begin[i] + .1, end[i], 'readouts'); c.b = c.e.querySelector('b'); c.e.querySelector('span').textContent = c.label || ''; }
    if (s.mark) { const e = put(i, Object.keys(NAMES).map(k => `<i data-k="${k}">${NAMES[k]}</i>`).join(''), begin[i] + .2, end[i], 'chips'); for (const k in s.mark) chips.push({e: e.querySelector(`[data-k=${k}]`), at: when(i, s.mark[k] === 1 ? .8 : s.mark[k])}); } });
  const style = document.createElement('style'); style.textContent = `#scene{background:${NIGHT}}.photo.clear::after{background:none}.chips{position:absolute;right:92px;bottom:70px;display:flex;gap:14px;opacity:0}.chips i{display:none;font:700 36px Archivo;padding:14px 30px;border-radius:40px;color:#fff;background:#ff6a00}.chips i.on{display:block}.ask{max-width:660px}.back{padding:26px 120px 30px 112px;margin:-26px 0 0 -112px;max-width:890px;background:linear-gradient(90deg,var(--b) 68%,transparent)}`; document.head.appendChild(style);
  const light = s => s.photo || s.clip ? false : s.car ? true : s.draw ? [PAPER, '#cfe0ff'].includes(s.bg || (s.day ? PAPER : NIGHT)) : !!s.day;
  const k0 = s => { const c = s.draw ? s.bg || (s.day ? PAPER : NIGHT) : s.day ? (s.engine !== undefined || Object.keys(rigs).includes(kind(s)) ? '#dfe5e9' : PAPER) : NIGHT; return c + 'd9'; };
  const info = (i, t) => { const s = shots[i], local = t - begin[i]; return {t: local, T: t, p: clamp01(local / (end[i] - begin[i])), k: (x, long = .6) => smooth((t - when(i, x)) / long), on: x => t >= when(i, x), since: x => Math.max(0, t - when(i, x)), ink: light(s) ? INK : PALE, long: end[i] - begin[i]}; };
  const above = shots.some(s => s.over) && layer(); if (above) { above.style.zIndex = 4; above.style.opacity = 1; above.innerHTML = '<svg class="full" viewBox="0 0 1920 1080" stroke-linejoin="round" stroke-linecap="round" font-family="Archivo"></svg>'; }
  function paint(i, t) { const s = shots[i], k = kind(s), tr = tracks[i], local = t - begin[i];
    if (k === 'photo') { const long = end[i] - begin[i], z = s.zoom || [1.03, 1.14], p = clamp01((local + .3) / (long + .6)); const m = s.layer.querySelector('img'); m.style.transformOrigin = s.origin || '50% 50%'; m.style.transform = `scale(${mixn(z[0], z[1], p)})`; return; }
    if (k === 'clip') { const f = s.frames[Math.max(0, Math.min(s.frames.length - 1, Math.floor(Math.max(0, local) * (s.rate || 1) * s.fps)))]; if (f.naturalWidth) s.canvas.getContext('2d').drawImage(f, 0, 0, 1920, 1080); return; }
    if (k === 'draw') { const d = info(i, t); s.svg.style.background = s.bg || (s.day ? PAPER : NIGHT); s.svg.innerHTML = `<g transform="translate(960 540) scale(${(1 + .06 * d.p).toFixed(5)}) translate(-960 -540)">${s.draw(d)}</g>`; return; }
    const model = {engine, cylinder, car, ...rigs}[k]; for (const n in tr) { const v = tr[n].fixed ?? at0(tr[n], t), [a, b] = n.split('.'); if (b) model[a][b] = v; else model.S[n] = v; }
    if (k === 'engine') { model.S.az += (s.view === 'side' ? 0 : (s.drift ?? .018) * (local - (end[i] - begin[i]) / 2)); model.S.turn = (s.turn || 0) + (s.spin ?? 130) * t; model.S.oy = 0; }
    if (k === 'cylinder') { const c = s.cylinder; if (!(s.go && Object.values(s.go).some(g => 'turn' in g))) model.S.turn = (c.turn || 0) + (c.rate ?? 170) * local; s.layer.style.background = blend(PAPER, NIGHT, model.S.night); }
    if (rigs[k]) { if (!s.view || s.view !== 'side') model.S.az += (s.drift ?? .012) * (local - (end[i] - begin[i]) / 2); if (!(s.go && Object.values(s.go).some(g => 'turn' in g))) model.S.turn = (s[k].turn || 0) + (s.spin ?? 40) * t; if (s.rollRate) model.S.roll += s.rollRate * local; }
    model.draw(t); }
  function draw(t) { let i = 0; while (i < shots.length - 1 && t >= begin[i + 1]) i++; const s = shots[i], p = shots[i - 1], fade = .28, k = p ? clamp01((t - begin[i]) / fade) : 1, shared = p && p.layer === s.layer; shots.forEach(x => { if (x.layer !== s.layer) x.layer.style.opacity = 0; }); paint(i, t); s.layer.style.zIndex = 2; s.layer.style.opacity = shared ? 1 : k; if (p && !shared && k < 1) { paint(i - 1, t); p.layer.style.zIndex = 1; p.layer.style.opacity = 1; }
    top.style.setProperty('--c', light(s) ? INK : PALE); top.style.setProperty('--b', s.photo || s.clip ? 'transparent' : s.car ? 'rgba(223,229,233,.8)' : k0(s)); for (const w of words) { const on = smooth((t - w.from) / .4) * (w.to >= SCENE.duration ? 1 : 1 - smooth((t - w.to + .22) / .2)); w.e.style.opacity = on; w.e.style.transform = `translateY(${(1 - smooth((t - w.from) / .45)) * 22}px)`; }
    if (above) above.firstChild.innerHTML = s.over ? `<g opacity="${k}">${s.over(info(i, t), rigs[kind(s)])}</g>` : ''; if (s.live) s.live.b.textContent = s.live.f(rigs[kind(s)], info(i, t));
    for (const c of chips) c.e.className = t >= c.at ? 'on' : ''; if (s.count) { const c = s.count, k = smooth((t - c.start) / (c.dur || 1.4)), v = mixn(c.from || 0, c.to, k); c.b.textContent = (c.fmt ? c.fmt(v) : Math.round(v).toLocaleString('en')) + (c.unit || ''); } }
  tl.eventCallback('onUpdate', () => draw(tl.time())); draw(0);
}
