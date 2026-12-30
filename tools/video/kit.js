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
let sceneFailed = false;
addEventListener('error', () => { sceneFailed = true; });
function finishScene() {
  if (sceneFailed) return; // without a timeline the render stops instead of making a broken scene
  tl.set({}, {}, SCENE.duration);
  window.__timelines = window.__timelines || {};
  window.__timelines.main = tl;
}
