// Shared by every scene. SCENE holds the scene's length and the time of each word.
//   tl                      the scene's timeline
//   at('friction disc')     the moment those words are spoken; at('disc', 2) for the second time
//   until('friction disc')  the moment they end
// Timing scenes this way means a re-voiced script moves the graphics by itself.
const tl = gsap.timeline({paused: true});
const plain = text => text.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, '').split(/\s+/).filter(Boolean);
function spoken(phrase, nth = 1) {
  const want = plain(phrase), said = SCENE.words.map(w => plain(w.word).join(''));
  for (let i = 0; i <= said.length - want.length; i++)
    if (want.every((word, k) => said[i + k] === word) && --nth === 0)
      return [SCENE.words[i], SCENE.words[i + want.length - 1]];
  throw new Error(`"${phrase}" is not spoken in ${SCENE.name}`);
}
const at = (phrase, nth) => spoken(phrase, nth)[0].start;
const until = (phrase, nth) => spoken(phrase, nth)[1].end;
// The "sound" block in a scene lists numbers that change, such as engine speed. The builder makes
// the sound from the same numbers (sound.py), so the picture and the sound always agree.
//   const engine = curve('engine');  engine(t)  the value at any time
const plan = () => JSON.parse(document.querySelector('#sound').textContent);
function moment(when) {
  if (typeof when === 'number') return when;
  if (when === 'end') return SCENE.duration;
  const [phrase, nth] = when.replace(/^after:/, '').split('#');
  return (when.startsWith('after:') ? until : at)(phrase, Number(nth || 1));
}
function curve(name) {
  const points = plan().curves[name].map(([when, value]) => [moment(when), value]);
  return t => {
    let value = points[0][1];
    for (let i = 1; i < points.length; i++) {
      const [a, from] = points[i - 1], [b, to] = points[i];
      if (t < a) break;
      const k = Math.min(1, Math.max(0, (t - a) / Math.max(b - a, 1e-6)));
      value = from + (to - from) * k * k * (3 - 2 * k);
    }
    return value;
  };
}
let sceneFailed = false;
addEventListener('error', () => { sceneFailed = true; });
function finishScene() {
  if (sceneFailed) return; // without a timeline the render stops instead of making a broken scene
  tl.set({}, {}, SCENE.duration);
  window.__timelines = window.__timelines || {};
  window.__timelines.main = tl;
}
// Helpers most scenes need: text(id, from, to) shows words for a while; photo(id, from, to) does the
// same for a full-screen photo and moves it slowly, so that the picture is never still.
const text = (id, from, to) => { tl.fromTo(id, {opacity: 0, y: 24}, {opacity: 1, y: 0, duration: .45, ease: 'power3.out'}, from); if (to !== undefined) tl.to(id, {opacity: 0, duration: .2}, to - .2); };
const photo = (id, from, to, move = {scale: 1.0}, end = {scale: 1.09}) => {
  tl.to(id, {opacity: 1, duration: .4}, from).fromTo(id + ' img', move, {...end, duration: to - from + .4, ease: 'none'}, from).to(id, {opacity: 0, duration: .4}, to);
};
