// One cylinder in a flat side view, drawn in millimetres. The piston, valves, gas and flame all follow
// one number, S.turn (crank degrees, 0 to 720 for a whole cycle, 0 = start of the intake stroke).
//   const cylinder = Cylinder(host, {duration: SCENE.duration});
//   tl.to(cylinder.S, {turn: 720, duration: 6, ease: 'none'}, at('first'));
//   tl.eventCallback('onUpdate', () => cylinder.draw(tl.time()));
// S.head, S.valves, S.cams, S.rod, S.gas ... show parts, 0 to 1. S.look turns a part blue: look.piston = 1.
function Cylinder(host, options = {}) {
  const NS = 'http://www.w3.org/2000/svg', svg = host.appendChild(document.createElementNS(NS, 'svg'));
  svg.setAttribute('class', 'full'); svg.setAttribute('stroke-linejoin', 'round'); svg.setAttribute('stroke-linecap', 'round');
  const R = 43, ROD = 142, BORE = 43, CROWN = 34, DECK = R + ROD + CROWN + 1, uid = 'gas' + document.querySelectorAll('svg').length;
  const S = {turn: 0, x: 0, y: -165, size: 480, // crank angle; centre and height of the view, in mm
    piston: 1, rod: 1, crank: 1, walls: 1, head: 1, valves: 1, cams: 1, plug: 1, gas: 1, dots: 1, water: 1, rings: 1, oil: 0, pan: 0,
    fire: 1, knock: 0, force: 0, pull: 0, up: 0, layer: 0, heatflow: 0, injector: 0, jet: 0, hold: 0, bend: 0, boost: 0, night: 0,
    diesel: 0, late: 0, float: 0, glow: 0};
  const look = {piston: 0, rod: 0, crank: 0, pin: 0, walls: 0, head: 0, intake: 0, exhaust: 0, cams: 0, springs: 0, plug: 0, rings: 0, ring1: 0, ring2: 0, ring3: 0, gasket: 0, injector: 0, water: 0};
  const mix = (a, b, k) => { const p = h => h[0] === '#' ? [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) : h.match(/\d+/g).map(Number), A = p(a), B = p(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * Math.max(0, Math.min(1, k)))).join()})`; };
  const BLUE = '#1b4dff', c = (base, k) => mix(base, BLUE, k), clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, SEEDS = Array.from({length: 150}, () => [rnd(), rnd(), rnd() * 6.28, rnd()]);
  const wrap = a => ((a % 720) + 720) % 720, lift = (a, open, length) => { const d = wrap(a - open); return d < length ? Math.sin(Math.PI * d / length) ** 1.4 : 0; };
  const pinY = a => { const t = a * Math.PI / 180; return -(R * Math.cos(t) + Math.sqrt(ROD * ROD - (R * Math.sin(t)) ** 2)); };
  const roof = x => -DECK - 17 * (1 - Math.abs(x) / BORE); // the chamber is a shallow tent
  function valve(side, open, blue, hot, float) { // side -1 intake, 1 exhaust
    const tilt = side * 21, x = side * 21, seat = roof(x) - 1, travel = 9.5 * open + float, base = side < 0 ? '#aeb7bf' : mix('#aeb7bf', '#ff7a1a', hot);
    const spring = Array.from({length: 7}, (_, i) => `L${i % 2 ? 9 : -9},${-62 - i * (3.9 - travel * .16)}`).join(' ');
    return `<g transform="translate(${x} ${seat}) rotate(${tilt})"><path d="M-9,-61 ${spring}" fill="none" stroke="${c('#7d8891', look.springs)}" stroke-width="2.6"/>
      <g transform="translate(0 ${travel})"><path d="M-15,1 L15,1 L14,-2 C6,-4 2.6,-10 2.6,-20 L2.6,-92 L-2.6,-92 L-2.6,-20 C-2.6,-10 -6,-4 -14,-2 Z" fill="${c(base, blue)}"/><rect x="-11" y="-94" width="22" height="7" rx="2" fill="${c('#8c969f', look.springs * .6)}"/></g></g>`;
  }
  function cam(side, open, turn, blue) { // the lobe points at the valve when it is fully open
    const x = side * 21, tilt = side * 21 * Math.PI / 180, seat = roof(x) - 1, d = 94 + 14, cx = x + Math.sin(tilt) * d, cy = seat - Math.cos(tilt) * d;
    return `<g transform="translate(${cx} ${cy}) rotate(${turn})"><path d="M-14,0 A14,14 0 1 1 14,0 C13,10 7,23.5 0,23.5 C-7,23.5 -13,10 -14,0 Z" fill="${c('#69747d', blue)}"/><circle r="5" fill="#2c333a"/></g>`;
  }
  const arrow = (x, y, length, width, colour, o) => o < .01 ? '' : `<path opacity="${o}" d="M${x - width / 2},${y} L${x + width / 2},${y} L${x + width / 2},${y + length * .68} L${x + width},${y + length * .68} L${x},${y + length} L${x - width},${y + length * .68} L${x - width / 2},${y + length * .68} Z" fill="${colour}"/>`;
  function draw(t = 0) {
    const a = wrap(S.turn), rad = a * Math.PI / 180, py = pinY(a), top = py - CROWN, cx = R * Math.sin(rad), cy = -R * Math.cos(rad);
    const inn = S.hold ? 0 : lift(a, -12, 232 + 45 * S.late), out = S.hold ? 0 : lift(a, 498, 232), intakeDone = clamp(a / 185), burn = clamp((a - 345 + 0) / 48) * S.fire, burnt = a > 345 && S.fire > 0;
    const volume = clamp((top + DECK) / 86), pressure = burnt ? clamp(1.2 - (a - 372) / 190) : 0;
    let gas = '#cfe0ff', dense = .35;
    if (a < 180) dense = .45; else if (a < 345) dense = .45 + .45 * clamp((a - 180) / 165);
    const chamber = `M${-BORE},${top} L${BORE},${top} L${BORE},${-DECK - 2.4} L0,${-DECK - 18} L${-BORE},${-DECK - 2.4} Z`, spent = clamp((a - 395) / 150);
    const cool = mix('#dfe9ff', '#5d8dff', dense), hot = mix(mix('#ffcf4a', '#ff7a00', clamp((a - 365) / 60)), '#b9aaa0', spent), fr = 6 + 112 * burn;
    let g = '';
    // water jackets and walls
    const wall = c('#7f8a94', look.walls), headC = c('#a9b3bb', look.head), b = S.bend * 5;
    if (S.pan) g += `<path opacity="${S.pan}" d="M-92,40 L92,40 L70,96 L-70,96 Z" fill="#4c555d"/><path opacity="${S.pan}" d="M-79,68 L79,68 L67,92 L-67,92 Z" fill="#d9981e"/>`;
    if (S.crank) g += `<g opacity="${S.crank}"><g transform="rotate(${a})"><path d="M-15,-50 L15,-50 L24,10 C52,18 54,56 0,60 C-54,56 -52,18 -24,10 Z" fill="${c('#5b656e', look.crank)}"/></g></g>`;
    if (S.gas) g += `<clipPath id="${uid}"><path d="${chamber}"/></clipPath><path d="${chamber}" fill="${burnt ? (burn >= 1 ? hot : cool) : cool}" opacity="${S.gas}"/>`
      + (burnt && burn < 1 ? `<g clip-path="url(#${uid})" opacity="${S.gas}"><circle cx="0" cy="${-DECK - 12}" r="${S.diesel ? fr * .9 : fr}" fill="#ff7a00"/><circle cx="0" cy="${-DECK - 12}" r="${fr * .82}" fill="#ffc23a"/><circle cx="0" cy="${-DECK - 12}" r="${fr * .5}" fill="#fff3c9"/></g>` : '')
      + (S.knock ? `<g clip-path="url(#${uid})" opacity="${S.knock}">${[0, 1, 2].map(i => `<circle cx="${BORE}" cy="${-DECK + 4}" r="${((t * 130 + i * 30) % 90)}" fill="none" stroke="#e8330a" stroke-width="3.6" opacity="${1 - ((t * 130 + i * 30) % 90) / 90}"/>`).join('')}<circle cx="${BORE - 3}" cy="${-DECK + 5}" r="13" fill="#e8330a"/></g>` : '');
    if (S.dots && S.gas) { const n = Math.round(62 * (1 + S.boost)), roofed = h => -DECK - h; let d = '';
      for (let i = 0; i < n; i++) { const [u, v, w, k] = SEEDS[i]; let show = a < 185 ? clamp((intakeDone - k * .85) * 8) : a > 520 ? clamp((k * .95 + .05 - (a - 520) / 200) * 8) : 1; if (!show) continue;
        const jig = burnt && a < 520 ? 1.6 : .5, x = (u * 2 - 1) * (BORE - 4) + jig * Math.sin(t * (6 + 9 * k) + w), y = top - 3 - (top + DECK - 1) * -1 * 0 - v * Math.max(5, top + DECK + 6) + jig * Math.cos(t * (7 + 8 * u) + w);
        d += `<circle cx="${x.toFixed(1)}" cy="${Math.max(y, roof(x) + 2.5).toFixed(1)}" r="${i % 15 === 0 && !S.diesel ? 2.5 : 1.7}" fill="${burnt && burn > .5 ? (spent > .5 ? '#6f665f' : '#fff0c4') : i % 15 === 0 && !S.diesel ? '#ff9d00' : '#1b4dff'}" opacity="${(show * .85).toFixed(2)}"/>`; }
      g += d; }
    if (S.layer) g += `<path d="M${-BORE + 1.6},${top - 1.6} L${BORE - 1.6},${top - 1.6}" stroke="#58a6ff" stroke-width="3.6" opacity="${S.layer}"/>`;
    if (S.jet) g += `<path d="M-52,-62 L${-20},${top + 26} M-52,-62 L${-6},${top + 26} M-52,-62 L6,${top + 26}" stroke="#f0a92b" stroke-width="3" opacity="${S.jet}" stroke-dasharray="7 5" stroke-dashoffset="${-t * 60}"/><rect x="-60" y="-66" width="12" height="9" rx="2" fill="#59636c" opacity="${S.jet}"/>`;
    // walls bend outwards when S.bend is set (exaggerated)
    if (S.walls) for (const s of [-1, 1]) g += `<g opacity="${S.walls}"><path d="M${s * BORE},-64 L${s * BORE},-150 Q${s * (BORE + b)},-190 ${s * BORE},${-DECK} L${s * 88},${-DECK} L${s * 88},-64 Z" fill="${wall}"/>
      <path d="M${s * 53},-112 L${s * 53},${-DECK + 12} L${s * 74},${-DECK + 12} L${s * 74},-112 Z" fill="${mix('#59646d', '#2f8dff', S.water * (.75 + .25 * look.water))}"/>${S.water > .3 ? [0, 1, 2, 3].map(i => `<circle cx="${s * (58 + 5 * i % 13)}" cy="${-116 - ((t * 26 + i * 27) % 88)}" r="2" fill="#d6ecff" opacity="${S.water}"/>`).join('') : ''}</g>`;
    if (S.oil) g += [-1, 1].map(s => `<path d="M${s * (BORE - .9)},-66 L${s * (BORE - .9)},${top}" stroke="#e39a17" stroke-width="2.4" opacity="${S.oil}"/>`).join('');
    // the head: a solid block with two ports, drawn as the wall colour around them
    if (S.head) { g += `<g opacity="${S.head}" transform="translate(0 ${-S.up * 26})"><path d="M-88,${-DECK - 2.4} L-88,${-DECK - 78} L88,${-DECK - 78} L88,${-DECK - 2.4} L${BORE},${-DECK - 2.4} L0,${-DECK - 18} L${-BORE},${-DECK - 2.4} Z" fill="${headC}"/>`;
      for (const s of [-1, 1]) { const x = s * 21, y = roof(x) - 2, flow = s < 0 ? inn : out; g += `<path d="M${x - 13},${y + 4.5 * s} L${x + 13},${y - 4.5 * s} C${x + s * 8 + 13},${y - 30} ${s * 62},${y - 33} ${s * 88},${y - 38} L${s * 88},${y - 14} C${s * 62},${y - 12} ${s * 44},${y - 10} ${x - 13},${y + 4.5 * s} Z" fill="${s < 0 ? mix('#eef4ff', '#6d99ff', .35 + .4 * flow + .25 * S.boost) : mix('#e8e4e1', '#ff8a2a', .2 + .75 * out)}"/>`; }
      g += `<path d="M-60,${-DECK - 58} h26 v12 h-26 Z M34,${-DECK - 58} h26 v12 h-26 Z" fill="${mix('#7b868f', '#2f8dff', S.water)}"/></g>`;
      g += `<rect x="-88" y="${-DECK - 2.4}" width="${88 - BORE}" height="2.6" fill="${c('#2b3238', look.gasket)}" opacity="${S.head}"/><rect x="${BORE}" y="${-DECK - 2.4}" width="${88 - BORE}" height="2.6" fill="${c('#2b3238', look.gasket)}" opacity="${S.head}"/>`; }
    if (S.valves) g += `<g opacity="${S.valves}" transform="translate(0 ${-S.up * 26})">${valve(-1, inn, look.intake, 0, S.float * 4)}${valve(1, out, look.exhaust, S.glow, 0)}</g>`;
    if (S.cams) g += `<g opacity="${S.cams}" transform="translate(0 ${-S.up * 26})">${cam(-1, inn, -21 + (a - 104) / 2, look.cams)}${cam(1, out, 21 + (a - 614) / 2, look.cams)}</g>`;
    if (S.plug) g += `<g opacity="${S.plug}" transform="translate(0 ${-S.up * 26})"><path d="M-4,${-DECK - 14} h8 v-22 h3 v-44 h-14 v44 h3 Z" fill="${c(S.diesel ? '#8a6a2a' : '#eceff1', look.plug)}" stroke="#59636c" stroke-width="1"/><path d="M0,${-DECK - 14} v4 M-3.4,${-DECK - 13} v6.5 h4.5" stroke="#3d464e" stroke-width="1.6" fill="none"/>${a > 338 && a < 352 && S.fire && !S.diesel ? `<path d="M0,${-DECK - 10} l-2,1.4 l3,1 l-2,1.6" stroke="#7fd0ff" stroke-width="2" fill="none"/><circle cx="0" cy="${-DECK - 8}" r="7" fill="#bfe6ff" opacity=".8"/>` : ''}</g>`;
    if (S.injector) g += `<g opacity="${S.injector}"><path d="M-92,${-DECK - 74} l16,14 l-7,8 l-16,-14 Z" fill="${c('#4d5760', look.injector)}"/>${inn > .1 ? [0, 1, 2].map(i => `<path d="M-79,${-DECK - 57} L${-46 + i * 5},${-DECK - 30 + i * 4}" stroke="#ffb02e" stroke-width="2.4" stroke-dasharray="4 4" stroke-dashoffset="${-t * 50}"/>`).join('') : ''}</g>`;
    // rod, piston and rings
    if (S.rod) g += `<g opacity="${S.rod}"><path d="M-7,${py} L7,${py} L${cx + 11},${cy} L${cx - 11},${cy} Z" fill="${c('#98a3ac', look.rod)}"/><circle cx="${cx}" cy="${cy}" r="21" fill="${c('#98a3ac', look.rod)}"/><circle cx="${cx}" cy="${cy}" r="13" fill="${c('#454e56', Math.max(look.pin, look.crank * .8))}"/></g>`;
    if (S.crank) g += `<circle cx="0" cy="0" r="15" fill="${c('#454e56', look.crank)}" opacity="${S.crank}"/><circle cx="0" cy="0" r="3" fill="#cfd6db" opacity="${S.crank}"/>`;
    if (S.piston) { const hotTop = mix('#c3cbd1', '#ff7a1a', S.heatflow * .75); g += `<g opacity="${S.piston}"><path d="M-41.6,${top} L41.6,${top} L41.6,${py + 22} L25,${py + 22} L22,${top + 22} L-22,${top + 22} L-25,${py + 22} L-41.6,${py + 22} Z" fill="${c(hotTop, look.piston)}"/><rect x="-24" y="${top + 5}" width="48" height="16" fill="${c(hotTop, look.piston)}"/><path d="M-14,${top + 16} h28 v${CROWN - 8} h-28 Z" fill="${c('#aab4bc', look.piston)}" opacity=".9"/><circle cx="0" cy="${py}" r="9.5" fill="${c('#59636c', look.rings * 0)}"/><circle cx="0" cy="${py}" r="5" fill="#dfe4e8"/>`;
      if (S.rings) for (const [i, y] of [[1, 6], [2, 12.5], [3, 19]]) for (const s of [-1, 1]) g += `<rect x="${s < 0 ? -42.9 : 34}" y="${top + y}" width="8.9" height="${i === 3 ? 4.2 : 3}" fill="${c('#2f373e', Math.max(look.rings, look['ring' + i]))}" opacity="${S.rings}"/>`;
      g += '</g>'; }
    if (S.heatflow) g += [-1, 1].map(s => [0, 1].map(i => `<path d="M${s * 14},${top + 9 + i * 7} L${s * (30 + 26 * ((t * .8 + i * .4) % 1))},${top + 9 + i * 7}" stroke="#ff7a00" stroke-width="3.4" opacity="${S.heatflow}"/>`).join('')).join('');
    if (S.force) { const f = S.force * (.35 + .65 * pressure); g += [-24, 0, 24].map(x => arrow(x, top - 34, 30, 9, '#ff5a00', f)).join(''); }
    if (S.pull) g += `<g transform="translate(0 ${top - 6}) scale(1 -1)">${arrow(0, 0, 52, 17, '#ff5a00', S.pull)}</g>`;
    svg.innerHTML = g; const w = S.size * 16 / 9; svg.setAttribute('viewBox', `${S.x - w / 2} ${S.y - S.size / 2} ${w} ${S.size}`);
  }
  return {S, look, draw, svg, pinY, DECK};
}
