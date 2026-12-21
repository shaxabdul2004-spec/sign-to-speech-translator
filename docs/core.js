/* SignSpeak AI – the logic with no screen, camera or speech in it.
 *
 * Kept separate so it can be tested automatically (tests/test_web.py runs these functions in a browser
 * and compares them with the Python versions):
 * - the letter model: the same maths as signmodel.py (x and y only)
 * - the J and Z movement rules: the same rules as motion.py
 * - "Did you mean…?": the closest common words to a misspelled word
 */

/* ---------- the letter model ---------- */
// MediaPipe gives x as a share of the picture's width and y as a share of its height, so in a tall phone
// picture a hand looks squashed. Multiplying x by width / height gives the hand its real shape (signmodel.true_shape).
export function trueShape(points, aspect) {
  return points.map(p => ({ x: p.x * aspect, y: p.y, z: p.z }));
}
export function normalize(points) {  // 21 points {x, y} -> 42 numbers: wrist at 0, biggest distance 1
  const w = points[0], out = [];
  for (const p of points) out.push(p.x - w.x, p.y - w.y);
  const biggest = Math.max(...out.map(Math.abs));
  return biggest > 0 ? out.map(v => v / biggest) : out;
}
export function predict(model, input) {  // a small neural network: ReLU hidden layer, softmax output
  let a = input;
  model.layers.forEach((layer, n) => {
    const z = layer.biases.slice();
    for (let i = 0; i < a.length; i++) {
      const row = layer.weights[i], v = a[i];
      if (v !== 0) for (let j = 0; j < z.length; j++) z[j] += v * row[j];
    }
    a = n < model.layers.length - 1 ? z.map(v => Math.max(0, v)) : z;
  });
  const top = Math.max(...a), e = a.map(v => Math.exp(v - top)), sum = e.reduce((s, v) => s + v, 0);
  return e.map(v => v / sum);
}
export function guess(model, points) {  // the model learned both hands (mirrored copies), so one look is enough
  const chances = predict(model, normalize(points));
  const i = chances.indexOf(Math.max(...chances));
  return { letter: model.letters[i], sure: chances[i] };
}

/* ---------- J and Z: letters made by moving the hand ---------- */
export const MOTION_MS = 1800, Z_MS = 3000;  // J looks at the last 1.8 s, Z at the last 3 s
export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const isStraight = (p, tip, joint) => dist(p[0], p[tip]) > dist(p[0], p[joint]) * 1.15;
export function fingerShape(p) {
  const index = isStraight(p, 8, 6), middle = isStraight(p, 12, 10), ring = isStraight(p, 16, 14), pinky = isStraight(p, 20, 18);
  if (pinky && !index && !middle && !ring) return "pinky";
  if (index && !middle && !ring && !pinky) return "index";
  return null;
}
export function trailFrame(t, pts) {  // what the movement rules need from one camera frame
  return { t, shape: fingerShape(pts), index: pts[8], pinky: pts[20], size: dist(pts[0], pts[9]) };
}
export function pathLength(points) {
  let total = 0;
  for (let i = 1; i < points.length; i++) total += dist(points[i - 1], points[i]);
  return total;
}
export function sidewaysStrokes(points, minimum) {  // across-back-across = 3
  let strokes = 0, direction = 0, extreme = points[0].x;
  const anchor = points[0].x;
  for (const { x } of points) {
    if (direction === 0) {
      if (Math.abs(x - anchor) > minimum) { direction = Math.sign(x - anchor); extreme = x; }
    } else if ((x - extreme) * direction > 0) {
      extreme = x;
    } else if (Math.abs(extreme - x) > minimum) {
      strokes++; direction = -direction; extreme = x;
    }
  }
  return strokes + (direction !== 0 ? 1 : 0);
}
export function detectMotion(trail, now) {  // trail: frames from trailFrame(), oldest first -> "J", "Z" or null
  const all = trail.filter(f => now - f.t <= Z_MS);
  const recent = all.filter(f => now - f.t <= MOTION_MS);
  if (recent.length >= 10) {   // J: the little finger draws a hook within 1.8 s
    const size = recent.reduce((sum, f) => sum + f.size, 0) / recent.length;
    const pinky = recent.filter(f => f.shape === "pinky").map(f => f.pinky);
    if (pinky.length >= recent.length * 0.7) {
      const drop = Math.max(...pinky.map(p => p.y)) - pinky[0].y;
      const sideways = Math.abs(pinky.at(-1).x - pinky[0].x);
      if (pathLength(pinky) > 1.4 * size && drop > 0.5 * size && sideways > 0.3 * size) return "J";
    }
  }
  // Z: the pointing finger goes across and diagonally down (tested on volunteers: slow phones need the
  // longer window, and fast movement blurs the finger, so every frame's fingertip is used)
  if (all.length < 6) return null;
  const size = all.reduce((sum, f) => sum + f.size, 0) / all.length;
  if (all.filter(f => f.shape === "index").length >= all.length * 0.5) {
    const tips = all.map(f => f.index);
    const height = Math.max(...tips.map(p => p.y)) - Math.min(...tips.map(p => p.y));
    if (sidewaysStrokes(tips, 0.3 * size) >= 2 && height > 0.35 * size) return "Z";
  }
  return null;
}

/* ---------- "Did you mean…?" ----------
   Letters the AI often mixes up (from the evaluation: U/V, P/X, G/X…) count as near misses,
   and a missing double letter (HELO -> HELLO) is cheap, because signing the same letter twice is hard. */
const NEAR = new Set();
"UV QX PX PR GX YG KV MS OD UB UR KR NT GL CO ES MN AS AE PH PG QG RV GH HX DX IY IJ".split(" ")
  .forEach(p => { NEAR.add(p); NEAR.add(p[1] + p[0]); });
export function editCost(a, b) {  // a = what was signed, b = a real word
  const prev = new Array(b.length + 1), cur = new Array(b.length + 1);
  for (let j = 0; j <= b.length; j++) prev[j] = j ? prev[j - 1] + (b[j - 1] === b[j - 2] ? 0.2 : 0.8) : 0;
  for (let i = 1; i <= a.length; i++) {
    cur[0] = prev[0] + 0.7;
    for (let j = 1; j <= b.length; j++) {
      const x = a[i - 1], y = b[j - 1];
      const sub = prev[j - 1] + (x === y ? 0 : NEAR.has(x + y) ? 0.35 : 1);
      const extra = prev[j] + (x === a[i - 2] ? 0.3 : 0.7);        // a letter added by mistake (often twice)
      const missed = cur[j - 1] + (y === b[j - 2] ? 0.2 : 0.8);    // a letter that did not register
      cur[j] = Math.min(sub, extra, missed);
    }
    for (let j = 0; j <= b.length; j++) prev[j] = cur[j];
  }
  return prev[b.length];
}
const dictionaries = new WeakMap();
export function suggestFor(word, words) {  // words: common words, most common first -> up to 3 fixes
  if (!words) return [];
  if (!dictionaries.has(words)) dictionaries.set(words, new Map(words.map((w, i) => [w, i])));
  const dict = dictionaries.get(words);
  word = word.toUpperCase();
  if (word.length < 2 || dict.has(word)) return [];
  const limit = word.length <= 3 ? 0.7 : word.length <= 5 ? 1.2 : 1.6;
  const found = [];
  for (const [w, rank] of dict) {
    if (Math.abs(w.length - word.length) > 2) continue;
    const c = editCost(word, w);
    if (c <= limit) found.push([c + rank / dict.size * 0.3, w]);
  }
  return found.sort((p, q) => p[0] - q[0]).slice(0, 3).map(p => p[1]);
}
