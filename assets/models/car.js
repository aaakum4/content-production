// A see-through rear-wheel-drive car that shows where each powertrain part sits. Needs assets/three.js.
//   const car = Car(host, {duration, engineRpm: t => 900, speedKmh: t => 40});
//   tl.to(car.S, {clutch: 1}, at('clutch'))   turns a part blue; path lights the whole route, 0 to 1
//   car.draw(t); car.place('#label', [x, y, z], [dx, dy], shown)
// The front of the car points left, so parts run in the same order as in clutch.js.
function Car(host, {duration, engineRpm = () => 0, speedKmh = () => 0}) {
  const T = THREE, PI = Math.PI, canvas = document.createElement('canvas'); host.prepend(canvas);
  const paint = new T.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true}); paint.setSize(1920, 1080, false);
  paint.toneMapping = T.ACESFilmicToneMapping;
  const world = new T.Scene(); world.background = new T.Color('#dfe5e9');
  world.environment = new T.PMREMGenerator(paint).fromScene(new T.RoomEnvironment(), .03).texture;
  const sun = new T.DirectionalLight(0xffffff, 2); sun.position.set(-2, 5, 4); world.add(sun);
  const camera = new T.PerspectiveCamera(26, 16 / 9, .05, 60);
  const S = {az: -.6, el: .2, size: 3.4, tx: 0, ty: .6, engine: 0, clutch: 0, gearbox: 0, shaft: 0, diff: 0, wheels: 0, path: 0, red: 0, lamp: 1};
  const BLUE = new T.Color('#1f55ff'), groups = {};
  const metal = (color, rough = .4, metalness = .9) => new T.MeshStandardMaterial({color, roughness: rough, metalness});
  function add(name, shape, material, x = 0, y = 0, z = 0, parent) {
    const g = groups[name] || (groups[name] = {node: new T.Group(), mats: []}); if (!g.node.parent) world.add(g.node);
    const mesh = new T.Mesh(shape, material); mesh.position.set(x, y, z); (parent || g.node).add(mesh);
    g.mats.push([material, material.color.clone()]); return mesh;
  }
  const along = (r1, r2, length, seg = 40) => new T.CylinderGeometry(r2, r1, length, seg).rotateZ(-PI / 2);
  const AXIS = .5;
  // Engine: block, head and four intake pipes, then a pulley that always turns.
  add('engine', new T.BoxGeometry(.58, .3, .3), metal('#8b9095', .55), -1.18, AXIS + .06);
  add('engine', new T.BoxGeometry(.6, .11, .22), metal('#3d4248'), -1.18, AXIS + .27);
  add('engine', new T.BoxGeometry(.5, .12, .22), metal('#3d4248'), -1.18, AXIS - .15);
  for (let i = 0; i < 4; i++) add('engine', new T.CylinderGeometry(.026, .026, .22, 16).rotateX(PI / 2), metal('#b9bec3'), -1.39 + i * .14, AXIS + .2, .2);
  const turning = new T.Group(); turning.position.set(-1.52, AXIS, 0); add('engine', along(.1, .1, .05), metal('#b9bec3'), 0, 0, 0, turning);
  for (let i = 0; i < 5; i++) add('engine', new T.BoxGeometry(.012, .15, .03).translate(0, .1, 0).rotateX(i * PI * .4), metal('#3d4248'), -.04, 0, 0, turning);
  groups.engine.node.add(turning);
  // Clutch, gearbox, driveshaft, differential.
  const plate = new T.Group(); plate.position.set(-.8, AXIS, 0); add('clutch', along(.165, .165, .035, 64), metal('#b9bec3'), -.03, 0, 0, plate); add('clutch', along(.15, .12, .05, 64), metal('#3d4248'), .015, 0, 0, plate);
  for (let i = 0; i < 6; i++) add('clutch', new T.CylinderGeometry(.01, .01, .02, 10).rotateZ(PI / 2), metal('#c9a85a'), .005, .152 * Math.cos(i * PI / 3), .152 * Math.sin(i * PI / 3), plate);
  groups.clutch.node.add(plate);
  add('gearbox', along(.16, .1, .41), metal('#8b9095', .55), -.555, AXIS); add('gearbox', along(.095, .06, .3), metal('#8b9095', .55), -.21, AXIS);
  add('gearbox', new T.CylinderGeometry(.013, .013, .28, 12).rotateZ(-.2), metal('#3d4248'), -.2, AXIS + .22); add('gearbox', new T.SphereGeometry(.035, 20, 14), metal('#15191d'), -.17, AXIS + .37);
  add('shaft', along(.03, .03, 1.22, 24), metal('#b9bec3'), .55, AXIS - .06).rotation.z = -.06;
  add('diff', new T.SphereGeometry(.13, 32, 24), metal('#8b9095', .55), 1.3, .4); add('diff', new T.CylinderGeometry(.025, .025, 1.4, 20).rotateX(PI / 2), metal('#b9bec3'), 1.3, .36);
  const wheels = [];
  for (const x of [-1.35, 1.3]) for (const z of [-.72, .72]) {
    const wheel = new T.Group(); wheel.position.set(x, .33, z); const name = x > 0 ? 'wheels' : 'front';
    add(name, new T.TorusGeometry(.255, .078, 20, 56), metal('#23282d', .85, .05), 0, 0, 0, wheel);
    add(name, new T.CylinderGeometry(.2, .2, .12, 48, 1, true).rotateX(PI / 2), metal('#b9bec3'), 0, 0, 0, wheel);
    for (let i = 0; i < 5; i++) add(name, new T.BoxGeometry(.05, .2, .03).translate(0, .1, 0).rotateZ(i * PI * .4), metal('#b9bec3'), 0, 0, Math.sign(z) * .04, wheel);
    groups[name].node.add(wheel); wheels.push(wheel);
  }
  // Body: a clear shell with a drawn outline.
  const glass = () => new T.MeshPhysicalMaterial({color: '#9fb0bd', transparent: true, opacity: .17, roughness: .15, metalness: 0, side: T.DoubleSide, depthWrite: false});
  function shell(points, width, arches) {
    const s = new T.Shape(); s.moveTo(...points[0]);
    points.slice(1).forEach(p => p.length === 2 ? s.lineTo(...p) : s.quadraticCurveTo(...p));
    if (arches) { s.lineTo(1.7, .3); s.absarc(1.3, .33, .4, -.07, PI + .07, false); s.lineTo(-.95, .3); s.absarc(-1.35, .33, .4, -.07, PI + .07, false); }
    s.closePath();
    const shape = new T.ExtrudeGeometry(s, {depth: width - .12, bevelEnabled: true, bevelSize: .05, bevelThickness: .06, bevelSegments: 3, curveSegments: 20}); shape.translate(0, 0, -(width - .12) / 2);
    const mesh = new T.Mesh(shape, glass()); mesh.renderOrder = 2; world.add(mesh);
    for (const z of [-width / 2, width / 2]) {
      const line = new T.LineLoop(new T.BufferGeometry().setFromPoints(s.getPoints(20).map(p => new T.Vector3(p.x, p.y, z))), new T.LineBasicMaterial({color: '#5b6873', transparent: true, opacity: z > 0 ? .9 : .35})); line.renderOrder = 3; world.add(line);
    }
  }
  shell([[-2.1, .3], [-2.22, .42, -2.2, .62], [-2.14, .8, -1.9, .84], [-1.3, .95, -.82, .97], [1.62, 1.03], [2.05, 1.03, 2.14, .92], [2.22, .6, 2.12, .3]], 1.66, true);
  shell([[-.8, .99], [-.35, 1.36, .05, 1.4], [.55, 1.44, .95, 1.34], [1.3, 1.22, 1.6, 1.04]], 1.34);
  // Road, with dashes that slide past, and a traffic light.
  const road = new T.Mesh(new T.PlaneGeometry(60, 5).rotateX(-PI / 2), new T.MeshStandardMaterial({color: '#cbd3d9', roughness: 1})); road.position.y = -.005; world.add(road);
  const dashes = []; for (let i = 0; i < 22; i++) { const d = new T.Mesh(new T.PlaneGeometry(.9, .09).rotateX(-PI / 2), new T.MeshBasicMaterial({color: '#f6f8fa'})); d.position.set(0, .002, 1.5); world.add(d); dashes.push(d); }
  const lamp = new T.Group(); lamp.position.set(-2.52, 0, -1.3); lamp.scale.setScalar(.72); world.add(lamp); const lights = [];
  const post = new T.Mesh(new T.CylinderGeometry(.03, .03, 1.5, 16), metal('#3d4248')); post.position.y = .75; lamp.add(post);
  const box = new T.Mesh(new T.BoxGeometry(.2, .52, .16), metal('#23282d', .7, .2)); box.position.y = 1.7; lamp.add(box);
  ['#ff2d1f', '#ffb000', '#23c552'].forEach((color, i) => { const m = new T.MeshBasicMaterial({color: '#3a4148'}); const bulb = new T.Mesh(new T.SphereGeometry(.058, 24, 16), m); bulb.position.set(.03, 1.86 - i * .16, .08); lamp.add(bulb); lights.push([m, new T.Color(color)]); });
  // Turning angles for every moment, so any frame can be drawn on its own.
  const STEP = 1 / 60, crank = [0], roll = [0];
  for (let t = 0; t <= duration + 1; t += STEP) { crank.push(crank.at(-1) + engineRpm(t) / 60 * PI * 2 * STEP / 14); roll.push(roll.at(-1) + speedKmh(t) / 3.6 * STEP / 3); }
  const OFF = new T.Color('#3a4148'), route = {engine: 0, clutch: .22, gearbox: .36, shaft: .58, diff: .8, wheels: .92}, spot = new T.Vector3();
  function draw(t) {
    const i = Math.min(crank.length - 1, Math.max(0, Math.round(t / STEP)));
    turning.rotation.x = plate.rotation.x = crank[i]; for (const w of wheels) w.rotation.z = roll[i] / .33;
    dashes.forEach((d, n) => { d.position.x = ((n * 2 + roll[i]) % 44) - 22; });
    for (const name in groups) {
      const lit = Math.max(S[name] || 0, name in route ? Math.min(1, Math.max(0, (S.path - route[name]) * 9)) : 0);
      for (const [m, base] of groups[name].mats) { m.color.copy(base).lerp(BLUE, lit * .85); m.emissive.copy(BLUE).multiplyScalar(lit * .2); }
    }
    lights[0][0].color.copy(OFF).lerp(lights[0][1], S.red); lights[2][0].color.copy(lights[2][1]).lerp(OFF, S.red);
    const d = S.size / 2 / Math.tan(26 * PI / 360);
    lamp.visible = S.lamp > .5;
    camera.position.set(S.tx + d * Math.cos(S.el) * Math.sin(S.az), S.ty + d * Math.sin(S.el), d * Math.cos(S.el) * Math.cos(S.az));
    camera.lookAt(S.tx, S.ty, 0); camera.updateMatrixWorld(); paint.render(world, camera);
  }
  // Labels on a thin line with a dot.
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'lines'); svg.setAttribute('viewBox', '0 0 1920 1080'); canvas.after(svg);
  const marks = {};
  function place(id, point, [dx, dy], shown) {
    const mark = marks[id] || (marks[id] = {line: svg.appendChild(document.createElementNS(NS, 'line')), dot: svg.appendChild(document.createElementNS(NS, 'circle')), tag: document.querySelector(id)});
    for (const k in mark) mark[k].style.opacity = shown; mark.dot.setAttribute('r', 7);
    spot.set(...point).project(camera); const x = (spot.x + 1) * 960, y = (1 - spot.y) * 540;
    for (const [k, v] of [['x1', x], ['y1', y], ['x2', x + dx * shown], ['y2', y + dy * shown]]) mark.line.setAttribute(k, v);
    mark.dot.setAttribute('cx', x); mark.dot.setAttribute('cy', y);
    mark.tag.style.transform = `translate(${x + dx * shown}px,${y + dy * shown + (dy < 0 ? -10 : 10)}px) translate(-50%,${dy < 0 ? '-100%' : '0'})`;
  }
  return {S, draw, place};
}
