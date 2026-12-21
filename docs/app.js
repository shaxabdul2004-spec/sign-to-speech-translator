/* SignSpeak AI – the app (loaded by index.html as a module) */
import * as core from "./core.js";
const { dist, detectMotion, Z_MS } = core;
// the hand tracker library is loaded in load(), in the background, so the page works at once

// Test-only: when opened from this computer, report progress to the local test server's log
const report = msg => { if (location.hostname === "localhost") fetch("/__log?" + encodeURIComponent(msg)).catch(() => {}); };
window.addEventListener("error", e => report("error: " + e.message));
window.addEventListener("unhandledrejection", e => report("rejection: " + (e.reason && (e.reason.name + " " + e.reason.message))));
report("script started");

let SURE = 0.7, HOLD_MS = 500;
const LOWER_MS = 270, FINISH_MS = 1500, SENTENCE_MS = 4000;  // hands down 1.5 s = word done, 4 s = sentence done
const TIPS = {
  A: "Make a fist. Rest your thumb against the side of your index finger.",
  B: "Flat hand, fingers together pointing up. Fold your thumb across your palm.",
  C: "Curve your fingers and thumb into a C, as if holding a cup.",
  D: "Index finger up. The other fingers touch your thumb in a small circle.",
  E: "Bend all four fingertips down onto your thumb, which lies across your palm.",
  F: "The OK sign: thumb and index finger touch, the other three fingers up.",
  G: "Hand on its side: index finger and thumb point sideways, parallel, like a small beak. Your palm faces you, not the camera.",
  H: "Hand on its side: index and middle fingers together, pointing sideways. Your palm faces you, not the camera.",
  I: "Make a fist with only your little finger up.",
  J: "Make an I, then draw a J in the air with your little finger: down, then curve.",
  K: "Peace sign with your thumb tip touching the middle finger between them.",
  L: "Index finger up and thumb out to the side, like the letter L.",
  M: "Fist with your thumb tucked under your first three fingers.",
  N: "Fist with your thumb tucked under your first two fingers.",
  O: "Touch all your fingertips to your thumb to make an O.",
  P: "Make a K, then turn it so your fingers point down. Your palm faces down, not the camera.",
  Q: "Make a G, then turn it so your finger and thumb point down. Your palm faces down, not the camera.",
  R: "Cross your middle finger over your index finger, both up.",
  S: "Fist with your thumb across the front of your fingers.",
  T: "Fist with your thumb tucked between your index and middle fingers.",
  U: "Index and middle fingers up and pressed together.",
  V: "The peace sign: index and middle fingers up and apart.",
  W: "Index, middle and ring fingers up and spread apart.",
  X: "Fist with your index finger raised and bent like a hook.",
  Y: "Thumb and little finger out, the other fingers curled.",
  Z: "Point with your index finger and draw a Z in the air: across, diagonally back, across.",
};
const BONES = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
const $ = id => document.getElementById(id);
const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch {} } };
const video = $("video"), canvas = $("canvas"), ctx = canvas.getContext("2d");

let model = null, landmarker = null, guideShapes = {}, voices = [], voice = null, rate = 1, spellLetters = store.get("spell") === "on";
let autoArmed = false;  // words/sentences finish automatically only after new letters were signed
let noHandSince = null, stream = null, running = false, lowSince = null, wasLow = false, lastLowAnnounce = 0;
const newSlot = () => ({ last: null, since: 0, added: null, missingSince: 0, trail: [], cooldownUntil: 0, lastAddTime: 0, lastAddLetter: null, seenSince: 0, attemptStart: null, confSum: 0, confN: 0 });
const SETTLE_MS = 300;   // a new hand must stay this long before it counts (fake "hands" flicker)
const MIN_HAND = 0.05;   // ignore "hands" smaller than this (wrist to middle knuckle, share of the picture)
let slots = [newSlot(), newSlot()];

/* ---------- theme ---------- */
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $("darkBtn").setAttribute("aria-pressed", theme === "dark");
  $("lightBtn").setAttribute("aria-pressed", theme === "light");
  $("darkSw").setAttribute("aria-checked", theme === "dark");
  store.set("theme", theme);
  if (model) drawGuide();
}
$("darkBtn").onclick = () => setTheme("dark");
$("lightBtn").onclick = () => setTheme("light");
$("darkSw").onclick = () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
setTheme(document.documentElement.dataset.theme === "light" ? "light" : "dark");

/* ---------- navigation highlight ---------- */
const links = [...document.querySelectorAll("nav a")];
const SECTIONS = ["translator", "guide", "history", "stats", "settings", "about"];
let navCurrent = "translator";
const markNav = id => {
  navCurrent = id;
  const shown = id === "translator" && mode === "practice" ? "practice" : id;  // practice lives in the translator section
  links.forEach(a => a.classList.toggle("on", a.getAttribute("href") === "#" + shown));
};
links.forEach(a => a.addEventListener("click", () => {
  const id = a.getAttribute("href").slice(1);
  if (id === "practice") { setMode("practice"); markNav("translator"); return; }
  if (id === "translator") setMode("translate");
  markNav(id);
}));
function updateNav() {  // highlight the section at the top of the screen
  const cut = innerHeight * 0.35, top = id => Math.round($(id).getBoundingClientRect().top);
  const passed = SECTIONS.filter(id => top(id) < cut);
  let pick = passed.length ? passed.at(-1) : "translator";
  const scrollable = document.documentElement.scrollHeight > innerHeight + 10;
  if (scrollable && scrollY > 0 && innerHeight + scrollY >= document.documentElement.scrollHeight - 4) pick = "about";
  if (passed.includes(navCurrent) && top(navCurrent) === top(pick)) pick = navCurrent;  // guide and settings share a row
  if (pick !== navCurrent) markNav(pick);
}
addEventListener("scroll", updateNav, { passive: true });

/* ---------- the AI and the J/Z rules live in core.js (shared with the automated tests) ---------- */
const guess = points => core.guess(model, points);

/* ---------- speech ---------- */
function say(text) {
  if (!("speechSynthesis" in window) || !text.trim()) return;
  if (listening) stopListening();  // don't write down our own voice as their reply
  const u = new SpeechSynthesisUtterance(text);
  if (voice) { u.voice = voice; u.lang = voice.lang; }
  u.rate = rate;
  speechSynthesis.speak(u);
}
function voiceScore(v) {  // higher = sounds more human
  let score = 0;
  if (/natural|neural/i.test(v.name)) score += 100;
  if (/google/i.test(v.name)) score += 50;
  if (/online/i.test(v.name)) score += 20;
  if (!v.localService) score += 10;
  if (/^en-(US|GB)/i.test(v.lang)) score += 5;
  return score;
}
function niceName(v) {
  const region = { "en-US": "US", "en-GB": "UK", "en-AU": "Australia", "en-CA": "Canada", "en-IN": "India", "en-IE": "Ireland", "en-NZ": "New Zealand", "en-ZA": "South Africa" }[v.lang] || v.lang;
  const name = v.name.replace(/^Microsoft\s+/i, "").replace(/\s*Online.*$/i, "").replace(/\s*-\s*English.*$/i, "").trim();
  return `${name} (${region})`;
}
function loadVoices() {
  const all = speechSynthesis.getVoices();
  voices = all.filter(v => v.lang.toLowerCase().startsWith("en"));
  if (!voices.length) voices = all;
  if (!voices.length) return;
  voices.sort((a, b) => voiceScore(b) - voiceScore(a));
  const select = $("voice");
  select.innerHTML = "";
  for (const [title, list] of [["Natural voices", voices.filter(v => voiceScore(v) >= 50)], ["Basic voices", voices.filter(v => voiceScore(v) < 50)]]) {
    if (!list.length) continue;
    const g = document.createElement("optgroup");
    g.label = title;
    for (const v of list) { const o = document.createElement("option"); o.value = voices.indexOf(v); o.textContent = niceName(v); g.append(o); }
    select.append(g);
  }
  const saved = voices.findIndex(v => v.name === store.get("voice2"));
  const pick = saved >= 0 ? saved : 0;
  select.value = pick; voice = voices[pick];
  $("voiceHint").hidden = voices.some(v => voiceScore(v) >= 50);
}
// Browsers often report their voices late, a few at a time (Edge's natural voices are online),
// so keep checking for a while instead of trusting the first list.
function watchVoices(seconds = 10) {
  let left = seconds * 2, lastCount = -1;
  const check = () => {
    const count = speechSynthesis.getVoices().length;
    if (count !== lastCount) { lastCount = count; loadVoices(); }
    if (--left > 0 && !voices.some(v => voiceScore(v) >= 50)) setTimeout(check, 500);
  };
  check();
}
$("voiceRetry").onclick = () => { $("voiceHint").hidden = true; speechSynthesis.cancel(); watchVoices(); };
if ("speechSynthesis" in window) { watchVoices(); speechSynthesis.onvoiceschanged = loadVoices; }
else $("voice").disabled = true;
$("voice").onchange = e => { voice = voices[+e.target.value]; store.set("voice2", voice.name); speechSynthesis.cancel(); say("Hi! This is how I sound."); };
$("rate").oninput = e => { rate = +e.target.value; $("rateOut").textContent = rate.toFixed(2).replace(/0$/, "") + "×"; };
$("rate").onchange = () => { speechSynthesis.cancel(); say("This is my speed."); };
$("threshold").oninput = e => { SURE = +e.target.value / 100; $("thrOut").textContent = e.target.value + "%"; };
$("hold").oninput = e => { HOLD_MS = +e.target.value * 1000; $("holdOut").textContent = (+e.target.value).toFixed(1) + " s"; };
$("spellSw").setAttribute("aria-checked", spellLetters);
$("spellSw").onclick = () => { spellLetters = !spellLetters; $("spellSw").setAttribute("aria-checked", spellLetters); store.set("spell", spellLetters ? "on" : "off"); };

/* ---------- sentence builder with undo / redo ---------- */
const input = $("sentence");
let past = [], future = [];
function remember() { past.push(input.value); if (past.length > 200) past.shift(); future = []; syncUndo(); }
function syncUndo() { $("undoBtn").disabled = !past.length; $("redoBtn").disabled = !future.length; }
function setSentence(text, save = true) { if (save) remember(); input.value = text; }
function manualEdit() { autoArmed = false; noHandSince = null; speechSynthesis.cancel(); }  // the user is fixing something: don't re-finish or keep talking
function undo() { if (!past.length) return; manualEdit(); const before = input.value; future.push(before); input.value = past.pop(); syncUndo(); noteRemoval(before, input.value); }
function redo() { if (!future.length) return; manualEdit(); past.push(input.value); input.value = future.pop(); syncUndo(); }
/* the sentence is shown as separate letters so new ones can be animated and highlighted;
   clicking it switches to the normal text box for typing */
const view = $("sentenceView");
let shownText = null;
function renderSentence() {
  const text = input.value;
  if (text === shownText) return;
  const grew = shownText !== null && text.length > shownText.length && text.startsWith(shownText);
  const from = grew ? shownText.length : text.length;
  let last = -1;
  if (grew) for (let i = text.length - 1; i >= from; i--) if (text[i].trim()) { last = i; break; }
  shownText = text;
  updateSuggest(text);
  view.setAttribute("aria-label", text.trim() ? `Sentence: ${text.trim().toLowerCase()}. Press Enter to edit.` : "Sentence is empty. Press Enter to type.");
  view.replaceChildren();
  if (!text) { const ph = document.createElement("span"); ph.className = "ph"; ph.textContent = "Signed letters appear here…"; view.append(ph); return; }
  let word = null;
  [...text].forEach((c, i) => {
    if (c === " ") { const sp = document.createElement("span"); sp.className = "sp"; sp.textContent = " "; view.append(sp); word = null; return; }
    if (!word) { word = document.createElement("span"); word.className = "w"; view.append(word); }
    const ch = document.createElement("span");
    ch.className = "ch" + (i >= from ? " new" : "") + (i === last ? " last" : "");
    ch.textContent = c;
    word.append(ch);
  });
}
setInterval(renderSentence, 60);
renderSentence();
function editSentence() {
  view.hidden = true; input.hidden = false;
  input.focus(); input.setSelectionRange(input.value.length, input.value.length);
}
view.onclick = editSentence;
view.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); editSentence(); } });
input.addEventListener("blur", () => { input.hidden = true; view.hidden = false; shownText = null; renderSentence(); });
input.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === "Escape") input.blur(); });
input.addEventListener("input", () => { autoArmed = false; noHandSince = null; wordTiming = null; });  // typed, not signed: not timed
let typingSnapshot = null;
input.addEventListener("focus", () => { typingSnapshot = input.value; });
input.addEventListener("blur", () => { if (typingSnapshot !== null && typingSnapshot !== input.value) { past.push(typingSnapshot); future = []; syncUndo(); } typingSnapshot = null; });
const currentWord = () => (input.value.match(/(\S+)$/) || ["", ""])[1];
function addLetter(letter) { setSentence(input.value + letter); }
/* signing speed: each word signed with the camera is timed from the start of its first letter until it is
   finished (hands down), the same way typing speed is measured: (letters + 1 space) / 5 = words */
let wordTiming = null;
function recordWordSpeed(word) {
  const ms = wordTiming ? performance.now() - wordTiming.start : 0;
  wordTiming = null;
  if (!ms || ms > 60000) return;  // not timed, or the user walked away
  const sp = stats.speed ||= { chars: 0, ms: 0, words: 0 };
  sp.chars += word.length + 1; sp.ms += ms; sp.words++;
  statsChanged();
}
function finishWord() {
  const w = currentWord();
  if (!w) return;
  recordWordSpeed(w);
  speechSynthesis.cancel();
  say(w.toLowerCase());
  setSentence(input.value + " ");
  showWordDone(w);
}
// the sentence = everything after the last full stop
const currentSentence = () => input.value.split(/[.!?]/).pop().trim();
function finishSentence() {
  const sentence = currentSentence();
  if (!sentence) return;
  speechSynthesis.cancel();                       // stop any leftover letters, then read it all in one go
  say(sentence.toLowerCase());
  rememberSpoken(sentence);
  addHistory(sentence);
  setSentence(input.value.trimEnd() + ". ");
  showWordDone(sentence, "Sentence complete:", "Read aloud · sign the next sentence");
}
let doneTimer = 0;
function showWordDone(word, title = "Word complete:", note = "Spoken aloud · keep your hands down to hear the whole sentence") {
  $("doneTitle").textContent = title; $("doneNote").textContent = note;
  announce(title + " " + word.toLowerCase());
  $("doneWord").textContent = "“" + word.toUpperCase() + "”";
  $("wordDone").hidden = true; void $("wordDone").offsetWidth; $("wordDone").hidden = false;  // restart the animation
  $("addedNote").hidden = true;
  view.classList.add("flash");
  setTimeout(() => view.classList.remove("flash"), 700);
  clearTimeout(doneTimer);
  doneTimer = setTimeout(() => { $("wordDone").hidden = true; }, 3000);
}

/* ---------- "Did you mean…?" ----------
   After a word is finished, if it is not a common English word, offer the closest real words.
   Letters the AI often mixes up (U/V, P/X, G/X… from the evaluation) count as near misses,
   and a missing double letter (HELO → HELLO) is cheap, because signing the same letter twice is hard. */
function suggestFor(word) { return core.suggestFor(word, window.WORDS); }
var FINISHED_WORD = /([A-Za-z]+)(\.? )$/;   // the last word, already finished (followed by a space)
var suggestFor_ = null, keptText = null;  // var: renderSentence() runs before this line
function updateSuggest(text) {
  if (!FINISHED_WORD) return;  // called once at startup, before this part of the script has run
  const m = text.match(FINISHED_WORD);
  const list = m && text !== keptText ? suggestFor(m[1]) : [];
  const key = list.join() + "|" + text;
  if (key === suggestFor_) return;
  suggestFor_ = key;
  $("suggest").hidden = !list.length;
  $("suggestList").replaceChildren(...list.map(w => {
    const b = document.createElement("button");
    b.className = "sug"; b.textContent = w; b.setAttribute("aria-label", `Replace with ${w}`);
    b.onclick = () => {
      manualEdit();
      setSentence(input.value.replace(FINISHED_WORD, w + "$2"));
      say(w.toLowerCase());
      announce(`Changed to ${w}`);
      $("suggest").hidden = true;
    };
    return b;
  }));
}
$("suggestKeep").onclick = () => { keptText = input.value; $("suggest").hidden = true; };

/* ---------- their reply: speech to big text, so a deaf user can read the answer ---------- */
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const SPEECH_LANG = { en: "en-US", zh: "zh-CN", hi: "hi-IN", es: "es-ES", ar: "ar-SA", fr: "fr-FR", bn: "bn-IN",
  pt: "pt-BR", ru: "ru-RU", id: "id-ID", ur: "ur-PK", uz: "uz-UZ" };
var rec = null, listening = false, heard = "";
function showReply(finalText, interim = "", message = "") {
  const box = $("replyText");
  box.replaceChildren();
  box.classList.toggle("has", !!(finalText || interim));
  if (finalText || interim) {
    box.append(finalText);
    if (interim) { const i = document.createElement("i"); i.textContent = interim; box.append(i); }
  } else box.textContent = message;
}
function setListening(on) {
  listening = on;
  $("listenBtn").setAttribute("aria-pressed", on);
  $("listenLbl").textContent = on ? "Stop listening" : "Listen to reply";
}
function startListening() {
  if (!Recognition) { showReply("", "", "Speech recognition is not supported in this browser. Try Chrome, Edge or Safari."); return; }
  speechSynthesis.cancel();
  heard = "";
  rec = new Recognition();
  rec.lang = SPEECH_LANG[window.I18N?.lang] || "en-US";
  rec.continuous = true;
  rec.interimResults = true;
  rec.onresult = e => {
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) heard += r[0].transcript.trim() + " ";
      else interim += r[0].transcript;
    }
    showReply(heard, interim);
  };
  rec.onerror = e => {
    if (e.error === "no-speech" || e.error === "aborted") return;
    stopListening();
    showReply("", "", e.error === "not-allowed" || e.error === "service-not-allowed"
      ? "Microphone permission denied. Allow the microphone in your browser settings."
      : "Could not hear the reply. Check your internet connection and microphone, then try again.");
  };
  rec.onend = () => { if (listening) { try { rec.start(); } catch { stopListening(); } } };  // browsers stop after a pause: keep going
  setListening(true);
  showReply("", "", "Listening… ask the other person to speak.");
  try { rec.start(); } catch { stopListening(); }
}
function stopListening() {
  if (!listening) return;
  setListening(false);
  try { rec.stop(); } catch {}
  if (heard.trim()) addHistory(heard, true);
  else if (!$("replyText").classList.contains("has")) showReply("", "", "Press “Listen to reply” and let the other person speak. Their words appear here in large text.");
}
$("listenBtn").onclick = () => listening ? stopListening() : startListening();

function deleteLetter() {
  const before = input.value;
  if (!before) return;
  manualEdit();
  const trimmed = before.replace(/[\s.]+$/, "");          // skip the space / full stop added when a word or sentence finished
  setSentence(trimmed.slice(0, -1));
  noteRemoval(trimmed, input.value);
  announce(trimmed ? "Deleted " + trimmed.at(-1) : "Deleted");
}
function speakAll() { speechSynthesis.cancel(); say(input.value.toLowerCase().replace(/\s+/g, " ")); rememberSpoken(input.value.trim()); addHistory(input.value); }
let lastSpoken = "";
function rememberSpoken(text) {
  if (!text) return;
  lastSpoken = text;
  $("replayBtn").disabled = false;
  $("replayBtn").title = "Say again: " + text;
}
$("replayBtn").onclick = () => { if (lastSpoken) { speechSynthesis.cancel(); say(lastSpoken.toLowerCase()); } };
$("undoBtn").onclick = undo;
$("redoBtn").onclick = redo;
$("spaceBtn").onclick = () => { if (input.value && !input.value.endsWith(" ")) { manualEdit(); setSentence(input.value + " "); } };
$("delBtn").onclick = deleteLetter;
const toggleSpeak = () => { if (speechSynthesis.speaking) { speechSynthesis.cancel(); announce("Stopped"); } else speakAll(); };
$("speakBtn").onclick = toggleSpeak;
let wasSpeaking = false;
setInterval(() => {  // show "Stop" while the voice is talking
  const talking = "speechSynthesis" in window && speechSynthesis.speaking;
  if (talking === wasSpeaking) return;
  wasSpeaking = talking;
  $("speakLbl").textContent = talking ? "Stop" : "Speak";
  $("speakBtn").setAttribute("aria-label", talking ? "Stop speaking" : "Speak sentence");
  const tb = $("tbSpeak"); if (tb) { tb.lastChild.textContent = talking ? "Stop" : "Speak"; tb.setAttribute("aria-label", talking ? "Stop speaking" : "Speak sentence"); }
}, 200);
$("clearBtn").onclick = () => { if (input.value) { manualEdit(); setSentence(""); } };
document.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && e.target !== input) { e.preventDefault(); e.shiftKey ? redo() : undo(); return; }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y" && e.target !== input) { e.preventDefault(); redo(); return; }
  if (["INPUT", "SELECT", "BUTTON"].includes(e.target.tagName)) return;
  if (e.code === "Space") { e.preventDefault(); if (!e.repeat) toggleSpeak(); }
  if (e.key === "Escape" && speechSynthesis.speaking) speechSynthesis.cancel();
  if (e.code === "Backspace") { e.preventDefault(); deleteLetter(); }
});

/* ---------- sign guide drawn from real recordings ---------- */
let showAll = false, selected = null;
const ORDER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
const FINGERS = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]];
const PALM = [0, 1, 2, 5, 9, 13, 17];
const SKIN = "#f5c7a1", SKIN_EDGE = "#9c6346";
function handSvg(letter) {  // a cartoon hand drawn from one real recorded example
  const base = guideShapes[letter] || guideShapes[letter === "J" ? "I" : "D"];
  if (!base) return "";
  const xs = base.map(p => p[0]), ys = base.map(p => p[1]);
  const minX = Math.min(...xs), minY = Math.min(...ys), w = Math.max(...xs) - minX, h = Math.max(...ys) - minY;
  const s = 44 / Math.max(w, h), ox = 32 - (minX + w / 2) * s, oy = 33 - (minY + h / 2) * s;
  const P = base.map(([x, y, z = 0]) => ({ x: x * s + ox, y: y * s + oy, z }));
  const width = Math.min(8.5, Math.max(4.8, Math.hypot(P[5].x - P[17].x, P[5].y - P[17].y) * 0.36));
  const f = n => n.toFixed(1);
  const line = ids => "M" + ids.map(i => `${f(P[i].x)} ${f(P[i].y)}`).join("L");
  const depth = ids => ids.reduce((sum, i) => sum + P[i].z, 0) / ids.length;
  // far parts first, near parts last, so curled fingers sit in front of the palm
  const parts = [{ ids: PALM, palm: true, z: depth(PALM) + 0.12 }]
    .concat(FINGERS.map((ids, n) => ({ ids, z: depth(ids), wide: n === 0 ? 1.12 : 1 })))
    .sort((a, b) => b.z - a.z);
  let svg = `<svg viewBox="0 0 64 64" aria-hidden="true"><g stroke-linecap="round" stroke-linejoin="round">`;
  for (const part of parts) {
    const d = line(part.ids) + (part.palm ? "Z" : ""), fw = width * (part.wide || 1);
    const fill = part.palm ? SKIN : "none", edgeFill = part.palm ? SKIN_EDGE : "none";
    svg += `<path d="${d}" fill="${edgeFill}" stroke="${SKIN_EDGE}" stroke-width="${f(fw + 2.4)}"/>`;
    svg += `<path d="${d}" fill="${fill}" stroke="${SKIN}" stroke-width="${f(fw)}"/>`;
  }
  svg += "</g>";
  const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent2").trim();
  const arrow = (d, head) => `<path d="${d}" fill="none" stroke="${accent}" stroke-width="2.2" stroke-dasharray="3.5 2.5" stroke-linecap="round"/><path d="${head}" fill="${accent}"/>`;
  if (letter === "J") svg += arrow("M15 5v11q0 7-6 7q-3 0-4-2", "M2.5 23.5 l1.2-5.2 3.8 3.6 z");
  if (letter === "Z") svg += arrow("M5 7h15l-15 13h15", "M20 16.5 l4 3.5 -4 3.5 z");
  return svg + "</svg>";
}
function drawGuide() {
  const box = $("tiles");
  box.innerHTML = "";
  for (const letter of showAll ? ORDER : ORDER.slice(0, 15)) {
    const b = document.createElement("button");
    b.className = "tile"; b.dataset.letter = letter;
    b.setAttribute("aria-pressed", letter === selected);
    b.setAttribute("aria-label", "Letter " + letter);
    b.innerHTML = `<b>${letter}</b>`;
    const img = new Image();
    img.src = `signs/${letter}.png`; img.alt = ""; img.loading = "lazy";
    img.onerror = () => img.replaceWith(document.createRange().createContextualFragment(handSvg(letter)));  // fallback drawing
    b.append(img);
    b.onclick = () => { selected = letter; $("tip").textContent = `${letter}: ${TIPS[letter]}`; drawGuide(); };
    box.append(b);
  }
  $("viewAll").textContent = showAll ? "Show fewer ←" : "View all 26 →";
}
$("viewAll").onclick = () => { showAll = !showAll; drawGuide(); };
let liveLetter = null;
function highlightLive(letters) {
  const key = letters.join("");
  if (key === liveLetter) return;
  liveLetter = key;
  document.querySelectorAll(".tile").forEach(t => t.classList.toggle("live", letters.includes(t.dataset.letter)));
}

/* ---------- drawing on the camera picture ---------- */
function drawHand(pts, letter, hold) {
  const W = canvas.width, H = canvas.height;
  const xy = pts.map(p => [p.x * W, p.y * H]);
  ctx.lineWidth = Math.max(2.5, W / 220); ctx.strokeStyle = "#3b82f6"; ctx.lineCap = "round";
  for (const [a, b] of BONES) { ctx.beginPath(); ctx.moveTo(...xy[a]); ctx.lineTo(...xy[b]); ctx.stroke(); }
  for (const [x, y] of xy) {
    ctx.beginPath(); ctx.arc(x, y, Math.max(4, W / 140), 0, 7);
    ctx.fillStyle = "#ffffff"; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = "#3b82f6"; ctx.stroke();
  }
  const left = Math.min(...xy.map(p => p[0])), top = Math.max(Math.min(...xy.map(p => p[1])) - 24, 44);
  const color = hold >= 1 ? "#34d399" : "#fbbf24", size = Math.round(W / 15);
  ctx.font = `800 ${size}px Outfit, Inter, sans-serif`;
  ctx.lineWidth = 6; ctx.strokeStyle = "rgba(0,0,0,.55)"; ctx.strokeText(letter || "?", left, top);
  ctx.fillStyle = color; ctx.fillText(letter || "?", left, top);
  ctx.fillStyle = "rgba(0,0,0,.5)"; ctx.fillRect(left, top + 9, 74, 7);
  ctx.fillStyle = color; ctx.fillRect(left, top + 9, 74 * Math.min(hold, 1), 7);
}

/* ---------- the main loop ---------- */
function assign(hands) {
  const present = s => s.missingSince === null;
  if (hands.length >= 2) return hands.slice(0, 2).sort((a, b) => a[0].x - b[0].x);
  if (hands.length === 1) {
    if (present(slots[1]) && !present(slots[0])) return [null, hands[0]];
    if (present(slots[0])) return [hands[0], null];
    return hands[0][0].x < 0.5 ? [hands[0], null] : [null, hands[0]];
  }
  return [null, null];
}

let lastVideoTime = -1;
let detectMs = 0, lastDetect = 0;  // how long the hand tracker takes on this device
function frame() {
  if (!running) return;
  requestAnimationFrame(frame);
  if (!landmarker || !model) {  // camera already on, AI still downloading
    $("status").textContent = `Camera is on. The AI is still loading… ${loadPct}%`;
    return;
  }
  if (video.readyState < 2 || video.currentTime === lastVideoTime) return;
  const now = performance.now();
  // on slow phones, leave time between checks so the picture stays smooth
  if (detectMs > 40 && now - lastDetect < detectMs * 1.3) return;
  lastVideoTime = video.currentTime;
  if (canvas.width !== video.videoWidth) { canvas.width = video.videoWidth; canvas.height = video.videoHeight; }
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  const t0 = performance.now();
  const result = landmarker.detectForVideo(video, now);
  detectMs = detectMs ? detectMs * 0.9 + (performance.now() - t0) * 0.1 : performance.now() - t0;
  lastDetect = now;
  const hands = (result.landmarks || []).map(h => h.map(p => ({ x: 1 - p.x, y: p.y, z: p.z })))  // mirror, like the Python app
    .filter(h => dist(h[0], h[9]) > MIN_HAND);                       // skip tiny fake "hands"
  const assigned = assign(hands);
  const aspect = video.videoWidth / video.videoHeight || 4 / 3;
  const shown = [], added = [], addInfo = [];
  let bestHold = 0, bestSure = 0, any = false, cutOff = false, bestGuess = null;
  checkLighting(now);

  slots.forEach((slot, n) => {
    const pts = assigned[n];
    if (!pts) {
      if (slot.missingSince === null) slot.missingSince = now;
      if (now - slot.missingSince >= LOWER_MS) slot.added = null;
      slot.last = null; slot.trail = [];
      return;
    }
    any = true;
    if (slot.missingSince !== null) { slot.seenSince = now; slot.attemptStart = now; }  // hand just appeared
    slot.missingSince = null;
    if (now - slot.seenSince < SETTLE_MS) { drawHand(pts, null, 0); return; }
    if (offEdge(pts)) { cutOff = true; slot.last = null; slot.trail = []; drawHand(pts, null, 0); return; }  // part of the hand is outside the picture
    const shape = core.trueShape(pts, aspect);  // the real hand shape, whatever the camera's width and height
    const g = guess(shape);
    if (g.sure > bestSure) bestGuess = g.letter;
    bestSure = Math.max(bestSure, g.sure);
    let letter = g.sure > SURE ? g.letter : null;
    if (slot.attemptStart === null && g.letter !== slot.added) slot.attemptStart = now;  // the user started a new hand shape

    slot.trail = slot.trail.filter(f => now - f.t <= Z_MS);
    slot.trail.push(core.trailFrame(now, shape));
    const moved = now > slot.cooldownUntil ? detectMotion(slot.trail, now) : null;
    if (moved) {
      // the still letter added at the start of the movement (e.g. I before J) is replaced
      if (mode === "translate" && now - slot.lastAddTime < Z_MS + 300 && input.value.endsWith(slot.lastAddLetter)) input.value = input.value.slice(0, -1);
      added.push(moved); addInfo.push({ letter: moved, conf: null, ms: null });
      slot.added = moved; slot.last = moved; slot.since = now;
      slot.trail = []; slot.cooldownUntil = now + 1000;
      report("motion " + moved);
    }
    if (now < slot.cooldownUntil) letter = slot.added;
    if (letter !== slot.last) { slot.last = letter; slot.since = now; slot.confSum = 0; slot.confN = 0; }
    if (letter && !moved) { slot.confSum += g.sure; slot.confN++; }
    const held = now - slot.since;
    if (!moved && letter && held >= HOLD_MS && letter !== slot.added) {
      slot.added = letter; added.push(letter);
      addInfo.push({ letter, conf: slot.confN ? slot.confSum / slot.confN : g.sure, ms: now - (slot.attemptStart ?? slot.since) });
      slot.attemptStart = null;
      slot.lastAddTime = now; slot.lastAddLetter = letter;
    }
    const hold = letter && letter === slot.added ? 1 : letter ? Math.min(held / HOLD_MS, 1) : 0;
    bestHold = Math.max(bestHold, hold);
    if (letter) shown.push(letter);
    drawHand(pts, letter, hold);
  });

  if (mode === "practice") {
    for (const a of addInfo) practiceResult(a.letter, now);
  } else {
    if (wordTiming && !currentWord()) wordTiming = null;  // the word was deleted, cleared or ended with the space button
    if (added.length && !wordTiming && !currentWord()) wordTiming = { start: now - (addInfo[0].ms ?? HOLD_MS) };
    for (const letter of added) { addLetter(letter); if (spellLetters) say(letter); report("added " + letter); }
    if (added.length) autoArmed = true;
    for (const a of addInfo) recordLetter(a.letter, a.conf, a.ms);
    if (added.length) { showAdded(added); lastSigned = { letter: added.at(-1), t: now }; }
  }
  if (any) noHandSince = null;
  else if (noHandSince === null) noHandSince = now;
  else if (mode === "translate" && autoArmed && now - noHandSince >= FINISH_MS && currentWord()) finishWord();
  else if (mode === "translate" && autoArmed && now - noHandSince >= SENTENCE_MS && currentSentence()) { finishSentence(); autoArmed = false; }

  // low confidence: a hand is there, but the AI is not sure enough to add a letter (shown after 0.6 s, so quick hand changes don't flash it)
  const unsure = any && !shown.length && !cutOff && bestGuess !== null;
  if (!unsure) lowSince = null; else if (lowSince === null) lowSince = now;
  const lowWarn = unsure && now - lowSince > 600;
  if (lowWarn && !wasLow) { bump(stats.unsure, bestGuess); statsChanged(); }
  if (lowWarn && !wasLow && now - lastLowAnnounce > 5000) { announce(`Low confidence. Maybe ${bestGuess}. Make the shape clearer.`); lastLowAnnounce = now; }
  wasLow = lowWarn;
  $("lowConf").hidden = !lowWarn;
  if (lowWarn) $("lowConfText").textContent = `Low confidence (${Math.round(bestSure * 100)}%) – make the shape clearer and hold still`;
  $("confMeter").classList.toggle("low", any && !shown.length);
  const seen = $("seen");
  seen.textContent = shown.join(" ") || (lowWarn ? bestGuess + "?" : "–");
  seen.classList.toggle("idle", !shown.length && !lowWarn);
  seen.classList.toggle("unsure", lowWarn);
  $("status").classList.toggle("warn", lowWarn || cutOff);
  $("status").textContent = !any ? (currentWord() ? "Keep your hands down to finish the word…" : currentSentence() ? "Keep your hands down to hear the whole sentence…" : "Show your hand to the camera")
    : cutOff && !shown.length ? "Part of your hand is outside the camera"
    : !shown.length ? (bestGuess && bestSure > 0.35 ? `Not sure – maybe “${bestGuess}”? Make the shape clearly and hold still` : "Not sure – make the hand shape clearly and hold still")
    : bestHold < 1 ? "Hold steady…" : "Letter recognised – lower your hand for the next one";
  if (cutOff) showAlert("edge", "Part of your hand is outside the camera", "Move your hand towards the middle, or sit a little further back.");
  else if (lighting === "dark") showAlert("dark", "The lighting is poor", "It is too dark to see your hand well. Turn on a light or face a window.");
  else if (lighting === "bright") showAlert("bright", "Too much light behind you", "Bright light behind your hand hides it. Turn so the light falls on your hand.");
  else showAlert(null);
  $("holdBar").style.width = `${bestHold * 100}%`;
  $("confBar").style.width = `${(any ? bestSure : 0) * 100}%`;
  $("confText").textContent = any ? Math.round(bestSure * 100) + "%" : "–";
  highlightLive(shown);

  // practice panel and the on-picture bar for phones / tablets
  const liveGuess = shown.join(" ") || (lowWarn ? bestGuess + "?" : "–");
  if (mode === "practice") {
    if (any && practice.startedAt === null) practice.startedAt = now;
    $("prSee").textContent = liveGuess;
    $("prSee").classList.toggle("match", shown.includes(practice.target));
    $("prSeeConf").textContent = any && bestGuess ? Math.round(bestSure * 100) + "%" : "";
    $("prHold").style.width = `${bestHold * 100}%`;
  }
  $("liveLetter").textContent = liveGuess;
  $("liveLetter").classList.toggle("unsure", !shown.length && lowWarn);
  const tail = input.value.trimEnd();
  const fb = $("stage").dataset.fb;
  $("liveImg").hidden = mode !== "practice";
  if (mode === "practice" && !$("liveImg").src.endsWith(`/${practice.target}.png`)) $("liveImg").src = `signs/${practice.target}.png`;
  $("liveText").textContent = mode === "practice"
    ? (fb === "ok" ? `✓ Correct! That's ${practice.target}` : fb === "bad" ? `✗ That looks like ${practice.lastWrong}. Sign ${practice.target}` : `Sign: ${practice.target}`)
    : tail ? (tail.length > 28 ? "…" + tail.slice(-28) : tail) : "Signed letters appear here";
}

/* ---------- camera ---------- */
/* ---------- screen reader announcements (only real events, never every frame) ---------- */
let srTimer = 0;
function announce(text) {
  const sr = $("sr");
  sr.textContent = "";
  clearTimeout(srTimer);
  srTimer = setTimeout(() => { sr.textContent = text; }, 60);
}

/* ---------- problem messages ---------- */
const PROBLEMS = {
  unsupported: ["The camera is unavailable in this browser", "Open the page in Chrome or Edge, using the https:// link."],
  denied: ["Camera permission was denied", "The app needs your camera to see your hands. To allow it:<ol><li>Click the camera icon or the lock at the left of the address bar.</li><li>Choose “Allow” for the camera.</li><li>Reload the page and press “Start camera”.</li></ol>"],
  missing: ["No camera found", "Connect a webcam, or check that your laptop camera is switched on, then press “Try again”."],
  busy: ["The camera is busy", "Another app (Zoom, Teams, the Camera app…) is using it. Close that app, then press “Try again”."],
  lost: ["The camera was disconnected", "Check the cable or connection, then press “Try again”."],
  other: ["The camera is unavailable", "Something stopped the camera from starting. Reload the page and try again."],
};
function problemFor(err) {
  if (!navigator.mediaDevices?.getUserMedia) return "unsupported";
  if (err.name === "NotAllowedError" || err.name === "SecurityError") return "denied";
  if (err.name === "NotFoundError" || err.name === "OverconstrainedError") return "missing";
  if (err.name === "NotReadableError" || err.name === "AbortError") return "busy";
  return "other";
}
function showStartProblem(errOrKey) {
  const [title, text] = PROBLEMS[typeof errOrKey === "string" ? errOrKey : problemFor(errOrKey)];
  $("startMsg").innerHTML = `<b>${title}</b>${text}`;
  $("startMsg").hidden = false;
  $("startNote").hidden = true;
}
let alertKey = null;
function showAlert(key, title, text) {
  if (alertKey === key) return;
  alertKey = key;
  $("camAlert").hidden = !key;
  if (key) { $("alertTitle").textContent = title; $("alertText").textContent = text; }
}
// lighting: check how bright the picture is about once a second
const lightCanvas = document.createElement("canvas"); lightCanvas.width = 32; lightCanvas.height = 24;
const lightCtx = lightCanvas.getContext("2d", { willReadFrequently: true });
let lastLightCheck = 0, darkChecks = 0, brightChecks = 0, lighting = "ok";
function checkLighting(now) {
  if (now - lastLightCheck < 1000) return;
  lastLightCheck = now;
  lightCtx.drawImage(video, 0, 0, 32, 24);
  const px = lightCtx.getImageData(0, 0, 32, 24).data;
  let total = 0;
  for (let i = 0; i < px.length; i += 4) total += 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2];
  const brightness = total / (px.length / 4);
  darkChecks = brightness < 60 ? darkChecks + 1 : 0;
  brightChecks = brightness > 225 ? brightChecks + 1 : 0;
  lighting = darkChecks >= 2 ? "dark" : brightChecks >= 2 ? "bright" : "ok";
}
const offEdge = pts => pts.some(p => p.x < 0.02 || p.x > 0.98 || p.y < 0.02 || p.y > 0.98);
let addedTimer = 0;
function showAdded(letters) {
  $("addedLetter").textContent = "“" + letters.join("") + "”";
  announce("Added " + letters.join(" "));
  $("addedNote").hidden = false;
  clearTimeout(addedTimer);
  addedTimer = setTimeout(() => { $("addedNote").hidden = true; }, 5000);
}
$("addedUndo").onclick = () => { undo(); $("addedNote").hidden = true; };

async function startCamera(deviceId) {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error("unsupported");
  if (stream) stream.getTracks().forEach(t => { t.onended = null; t.stop(); });
  const phone = /Android|iPhone|iPad|Mobi/i.test(navigator.userAgent);
  const size = phone ? { width: { ideal: 480 }, height: { ideal: 360 } } : { width: { ideal: 640 }, height: { ideal: 480 } };
  const video_ = deviceId ? { deviceId: { exact: deviceId }, ...size } : { facingMode: "user", ...size };
  stream = await navigator.mediaDevices.getUserMedia({ video: video_, audio: false });
  video.srcObject = stream;
  stream.getVideoTracks()[0].onended = () => {  // unplugged or taken by another app
    running = false; $("stopBtn").hidden = true;
    $("camDot").classList.remove("live");
    $("camState").textContent = "Camera off";
    showAlert(null);
    $("start").hidden = false;
    $("startBtn").disabled = false;
    $("startBtn").textContent = "Try again";
    showStartProblem("lost");
    syncCompact();
    report("camera track ended");
  };
  await video.play();
  if (video.videoWidth) $("stage").style.aspectRatio = `${video.videoWidth} / ${video.videoHeight}`;  // phones often give a tall picture
  $("startMsg").hidden = true;
  $("startNote").hidden = false;
  $("camDot").classList.add("live");
  $("camState").textContent = "Camera active";
  report("camera running " + video.videoWidth + "x" + video.videoHeight);
}
async function listCameras() {
  const cams = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === "videoinput");
  const select = $("camera"), current = stream && stream.getVideoTracks()[0]?.getSettings().deviceId;
  select.innerHTML = "";
  cams.forEach((c, i) => { const o = document.createElement("option"); o.value = c.deviceId; o.textContent = c.label || `Camera ${i + 1}`; select.append(o); });
  if (current) select.value = current;
}
$("camera").onchange = async e => {
  try { await startCamera(e.target.value); } catch (err) {
    report("switch failed: " + err.name);
    running = false; showAlert(null); $("stopBtn").hidden = true;
    $("camDot").classList.remove("live"); $("camState").textContent = "Camera off";
    $("start").hidden = false; $("startBtn").disabled = false; $("startBtn").textContent = "Try again";
    showStartProblem(err);
    syncCompact();
  }
};
function stopCamera() {
  running = false;
  if (stream) stream.getTracks().forEach(t => { t.onended = null; t.stop(); });
  stream = null; video.srcObject = null;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  slots = [newSlot(), newSlot()]; noHandSince = null;
  showAlert(null);
  $("stopBtn").hidden = true;
  $("camDot").classList.remove("live"); $("camState").textContent = "Camera off";
  $("start").hidden = false; $("startMsg").hidden = true; $("startNote").hidden = false;
  $("startNote").textContent = "Camera is off. Your sentence is kept.";
  $("startBtn").disabled = false; $("startBtn").textContent = "Start camera";
  $("seen").textContent = "–"; $("seen").classList.add("idle");
  $("status").textContent = "Camera is off – press “Start camera” to continue";
  $("holdBar").style.width = "0%"; $("confBar").style.width = "0%"; $("confText").textContent = "–";
  highlightLive([]);
  syncCompact();
  $("lowConf").hidden = true; $("confMeter").classList.remove("low"); $("seen").classList.remove("unsure"); $("status").classList.remove("warn");
  $("startBtn").focus();
  announce("Camera off. Your sentence is kept.");
  report("camera stopped by user");
}
$("stopBtn").onclick = stopCamera;
$("startBtn").onclick = async () => {
  report("Start clicked");
  $("startBtn").disabled = true;
  $("startBtn").textContent = "Starting camera…";
  try {
    await startCamera();
    $("start").hidden = true;
    $("stopBtn").hidden = false;
    $("stopBtn").focus();
    announce("Camera on. Show your hand to the camera.");
    running = true;
    syncCompact();
    if (mode === "practice") setTarget(practice.target);
    requestAnimationFrame(frame);
    listCameras().catch(() => {});
  } catch (err) {
    report("camera failed: " + err.name + " " + err.message);
    $("startBtn").disabled = false;
    $("startBtn").textContent = "Try again";
    showStartProblem(err);
  }
};

/* ---------- start-up ---------- */
let loadPct = 0;
async function fetchWithProgress(url, onPct) {  // download a big file and report how far it got
  const res = await fetch(url);
  if (!res.ok || !res.body) throw new Error("download failed: " + url);
  const total = +res.headers.get("content-length") || 7800000;
  const reader = res.body.getReader(), parts = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value); got += value.length;
    onPct(Math.min(99, Math.round(got / total * 100)));
  }
  const all = new Uint8Array(got);
  let at = 0;
  for (const p of parts) { all.set(p, at); at += p.length; }
  return all;
}
function showLoad(pct) {
  loadPct = pct;
  if (!running) $("startNote").textContent = `You can start the camera now. The AI is loading in the background… ${pct}%`;
}
async function load() {
  try {
    const [m, shapes] = await Promise.all([
      fetch("model.json").then(r => { if (!r.ok) throw new Error("model.json missing"); return r.json(); }),
      fetch("guide.json").then(r => r.ok ? r.json() : {}).catch(() => ({})),
    ]);
    model = m; guideShapes = shapes;
    drawGuide();
    showLoad(0);
    // the library and the hand model download at the same time
    const handModelP = fetchWithProgress("models/hand_landmarker.task", showLoad);
    const { HandLandmarker, FilesetResolver } = await import("./vendor/mediapipe/vision_bundle.mjs");
    const [files, handModel] = await Promise.all([FilesetResolver.forVisionTasks(new URL("vendor/mediapipe/wasm", location.href).href), handModelP]);
    landmarker = await HandLandmarker.createFromOptions(files, {
      baseOptions: { modelAssetBuffer: handModel },
      runningMode: "VIDEO", numHands: 2, minHandDetectionConfidence: 0.6, minHandPresenceConfidence: 0.6, minTrackingConfidence: 0.5,
    });
    loadPct = 100;
    document.documentElement.dataset.ai = "ready";  // lets automated tests know the AI has loaded
    if (!running) $("startNote").textContent = "Your video stays on your device. Nothing is uploaded.";
    report("AI loaded");
  } catch (err) {
    report("load failed: " + err.name + " " + err.message);
    $("startNote").textContent = "The AI failed to load. Check your internet connection and refresh the page.";
    $("status").textContent = "The AI failed to load – check your internet connection and refresh the page.";
  }
}

/* ---------- statistics (kept in this browser only) ---------- */
const STATS_KEY = "signspeak-stats";
const freshStats = () => ({ since: Date.now(), letters: {}, corrected: {}, unsure: {}, practice: {} });
let stats = (() => { try { const v = JSON.parse(store.get(STATS_KEY)); return v && v.letters ? v : freshStats(); } catch { return freshStats(); } })();
let statsTimer = 0;
function statsChanged() { clearTimeout(statsTimer); statsTimer = setTimeout(() => { store.set(STATS_KEY, JSON.stringify(stats)); renderStats(); }, 300); }
const bump = (obj, key, n = 1) => { obj[key] = (obj[key] || 0) + n; };
const pct = v => Math.round(v * 100) + "%";
const secs = ms => (ms / 1000).toFixed(1) + " s";
function recordLetter(letter, conf, ms) {
  const s = stats.letters[letter] ||= { n: 0, confSum: 0, confN: 0, timeSum: 0, timeN: 0 };
  s.n++;
  if (conf != null) { s.confSum += conf; s.confN++; }
  if (ms != null) { s.timeSum += ms; s.timeN++; }
  statsChanged();
}
let lastSigned = null;  // the last letter added by signing, so a quick undo/delete counts as a correction
function noteRemoval(before, after) {
  if (!lastSigned || performance.now() - lastSigned.t > 15000 || after !== before.slice(0, -1)) return;
  if (before.at(-1) === lastSigned.letter) { bump(stats.corrected, lastSigned.letter); lastSigned = null; statsChanged(); }
}
function recordPractice(target, got, ms) {
  const p = stats.practice[target] ||= { tries: 0, ok: 0, timeSum: 0, confused: {} };
  p.tries++;
  if (got === target) { p.ok++; p.timeSum += ms; } else bump(p.confused, got);
  statsChanged();
}
function letterIssues() {  // letters ranked by how much trouble they caused
  const issues = {};
  const add = (letter, score, note) => { const i = issues[letter] ||= { score: 0, notes: [] }; i.score += score; i.notes.push(note); };
  for (const [t, p] of Object.entries(stats.practice)) {
    const wrong = p.tries - p.ok;
    if (wrong) {
      const top = Object.entries(p.confused).sort((a, b) => b[1] - a[1])[0];
      add(t, wrong * 2, `practice ${p.ok} of ${p.tries} correct, mistaken for ${top[0]}`);
    }
  }
  for (const [c, k] of Object.entries(stats.corrected)) add(c, k * 1.5, `corrected ${k}×`);
  for (const [c, k] of Object.entries(stats.unsure)) add(c, k * 0.5, `AI unsure ${k}×`);
  return Object.entries(issues).sort((a, b) => b[1].score - a[1].score);
}
function renderStats() {
  let n = 0, confSum = 0, confN = 0, timeSum = 0, timeN = 0, prT = 0, prOk = 0;
  for (const s of Object.values(stats.letters)) { n += s.n; confSum += s.confSum; confN += s.confN; timeSum += s.timeSum; timeN += s.timeN; }
  for (const p of Object.values(stats.practice)) { prT += p.tries; prOk += p.ok; }
  const fixes = Object.values(stats.corrected).reduce((a, b) => a + b, 0);
  $("stN").textContent = n;
  $("stConf").textContent = confN ? pct(confSum / confN) : "–";
  $("stTime").textContent = timeN ? secs(timeSum / timeN) : "–";
  $("stFix").textContent = n ? `${fixes} (${pct(fixes / n)})` : "–";
  $("stPr").textContent = prT ? pct(prOk / prT) : "–";
  const sp = stats.speed;
  $("stWpm").textContent = sp && sp.words ? (sp.chars / 5 / (sp.ms / 60000)).toFixed(1) : "–";
  const ul = $("workList");
  ul.replaceChildren();
  const list = letterIssues().slice(0, 5);
  if (!list.length) {
    const li = document.createElement("li"); li.className = "none";
    li.textContent = n || prT ? "No problem letters so far." : "No data yet. Sign some letters, or try Practice mode.";
    ul.append(li);
  }
  for (const [letter, info] of list) {
    const li = document.createElement("li");
    const b = document.createElement("b"); b.textContent = letter;
    const span = document.createElement("span"); span.textContent = info.notes.join(" · ");
    const btn = document.createElement("button"); btn.className = "chip"; btn.textContent = "Practise";
    btn.setAttribute("aria-label", "Practise " + letter);
    btn.onclick = () => { setMode("practice"); setTarget(letter); markNav("translator"); $("practice").scrollIntoView({ behavior: "smooth" }); $("modePr").focus({ preventScroll: true }); };
    li.append(b, span, btn); ul.append(li);
  }
  const rows = ORDER.filter(l => stats.letters[l] || stats.corrected[l] || stats.unsure[l] || stats.practice[l]).map(l => {
    const s = stats.letters[l], p = stats.practice[l];
    const cells = [l, s ? s.n : 0, s && s.confN ? pct(s.confSum / s.confN) : "–", s && s.timeN ? secs(s.timeSum / s.timeN) : "–",
      stats.corrected[l] || 0, stats.unsure[l] || 0, p ? `${p.ok}/${p.tries}` : "–"];
    return "<tr>" + cells.map((c, i) => i ? `<td>${c}</td>` : `<th scope="row">${c}</th>`).join("") + "</tr>";
  });
  $("statRows").innerHTML = rows.join("") || '<tr><td colspan="7">No data yet.</td></tr>';
  markPicker();
}
function markPicker() {
  document.querySelectorAll("#prPicker button").forEach(b => {
    const l = b.dataset.letter, done = (stats.practice[l]?.ok || 0) > 0, isHard = hard.has(l);
    b.classList.toggle("done", done);
    b.classList.toggle("hard", isHard);
    b.setAttribute("aria-label", `Practise ${l}${done ? ", got right before" : ""}${isHard ? ", marked hard" : ""}`);
  });
}
$("statsReset").onclick = () => {
  if (!confirm(window.I18N ? I18N.t("Reset all statistics? This cannot be undone.") : "Reset all statistics? This cannot be undone.")) return;
  stats = freshStats(); store.set(STATS_KEY, JSON.stringify(stats)); renderStats(); announce("Statistics reset");
};

/* ---------- history of sentences (kept in this browser only) ---------- */
const HIST_KEY = "signspeak-history";
let histItems = (() => { try { const v = JSON.parse(store.get(HIST_KEY)); return Array.isArray(v) ? v : []; } catch { return []; } })();
function saveHistory() { store.set(HIST_KEY, JSON.stringify(histItems)); renderHistory(); }
function addHistory(text, isReply = false) {
  text = text.trim().replace(/\s+/g, " ");
  if (!text) return;
  if (histItems[0]?.text === text) histItems[0].t = Date.now();
  else histItems.unshift(isReply ? { text, t: Date.now(), reply: 1 } : { text, t: Date.now() });
  histItems = histItems.slice(0, 50);
  saveHistory();
}
const clock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
const dayClock = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
function when(t) {
  const ago = (Date.now() - t) / 1000;
  if (ago < 60) return "just now";
  if (ago < 3600) return Math.floor(ago / 60) + " min ago";
  return new Date(t).toDateString() === new Date().toDateString() ? "today " + clock.format(t) : dayClock.format(t);
}
const ICONS = {
  play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 9v6h4l5 4V5L7 9zm13.5 3A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4z"/></svg>',
  copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/></svg>',
  del: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 6h18M8 6V4h8v2M6 6l1 14a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-14"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12.5l5 5L20 6.5"/></svg>',
};
function renderHistory() {
  const ul = $("histList");
  ul.replaceChildren();
  $("histClear").hidden = !histItems.length;
  if (!histItems.length) {
    const li = document.createElement("li"); li.className = "empty";
    li.textContent = "No sentences yet. Finished sentences and everything you speak will appear here.";
    ul.append(li); return;
  }
  histItems.forEach((item, i) => {
    const li = document.createElement("li");
    const txt = document.createElement("span"); txt.className = "txt"; txt.textContent = item.text;
    if (item.reply) { const tag = document.createElement("span"); tag.className = "tag"; tag.textContent = "Reply"; txt.prepend(tag); }
    const tm = document.createElement("time"); tm.dateTime = new Date(item.t).toISOString(); tm.dataset.t = item.t; tm.textContent = when(item.t);
    const acts = document.createElement("span"); acts.className = "acts";
    const short = (item.text.length > 32 ? item.text.slice(0, 32) + "…" : item.text).toLowerCase();
    const button = (icon, label, run) => {
      const b = document.createElement("button"); b.className = "mini " + icon; b.innerHTML = ICONS[icon]; b.title = label;
      b.setAttribute("aria-label", `${label}: ${short}`); b.onclick = () => run(b); return b;
    };
    acts.append(
      button("play", "Replay", () => { speechSynthesis.cancel(); say(item.text.toLowerCase()); }),
      button("copy", "Copy", b => copyText(item.text, b)),
      button("del", "Delete", () => {
        histItems.splice(i, 1); saveHistory(); announce("Sentence deleted");
        const dels = document.querySelectorAll("#histList .mini.del");
        (dels[i] || dels[i - 1] || $("histTitle").closest("section").querySelector("button"))?.focus();
      }));
    li.append(txt, acts, tm);
    ul.append(li);
  });
}
async function copyText(text, btn) {
  try { await navigator.clipboard.writeText(text); }
  catch { const t = document.createElement("textarea"); t.value = text; document.body.append(t); t.select(); document.execCommand("copy"); t.remove(); }
  btn.classList.add("copied"); btn.innerHTML = ICONS.check; announce("Copied");
  setTimeout(() => { btn.classList.remove("copied"); btn.innerHTML = ICONS.copy; }, 1500);
}
$("histClear").onclick = () => {
  if (!confirm(window.I18N ? I18N.t("Delete all saved sentences?") : "Delete all saved sentences?")) return;
  histItems = []; saveHistory(); announce("History cleared");
};
setInterval(() => document.querySelectorAll("#histList time").forEach(t => { t.textContent = when(+t.dataset.t); }), 30000);

/* ---------- practice mode: sign the letter shown, get feedback ---------- */
let mode = "translate";
const practice = { target: null, order: store.get("signspeak-order") || "smart", startedAt: null, done: false, ok: 0, tries: 0, streak: 0, timeSum: 0, nextTimer: 0, newRound: false };
// letters the user marked "I find this hard" (kept in this browser)
const hard = new Set((() => { try { return JSON.parse(store.get("signspeak-hard")) || []; } catch { return []; } })());
const saveHard = () => store.set("signspeak-hard", JSON.stringify([...hard]));
// one round = a queue of letters; a letter you got right does not come back until the next round
let queue = [], round = { total: 0, note: "" };
function setMode(next) {
  if (next === mode) return;
  mode = next;
  $("modeTr").setAttribute("aria-pressed", mode === "translate");
  $("modePr").setAttribute("aria-pressed", mode === "practice");
  $("trPanel").hidden = mode !== "translate";
  $("prPanel").hidden = mode !== "practice";
  $("trTitle").textContent = mode === "practice" ? "Practice" : "Fingerspelling";
  noHandSince = null;
  if (mode === "practice") setTarget(practice.target || pickNext());
  else clearTimeout(practice.nextTimer);
  if (navCurrent === "translator") markNav("translator");
  syncCompact();
  announce(mode === "practice" ? "Practice mode" : "Spell mode");
}
$("modeTr").onclick = () => setMode("translate");
$("modePr").onclick = () => setMode("practice");
const mastered = l => { const p = stats.practice[l]; return !!p && p.ok >= 2 && p.ok === p.tries && !hard.has(l); };
const struggled = l => { const p = stats.practice[l]; return (!!p && p.tries > p.ok) || (stats.corrected[l] || 0) > 0; };
function spread(counts) {  // shuffle, keeping copies of the same letter apart
  const out = [], left = { ...counts };
  let total = Object.values(left).reduce((a, b) => a + b, 0);
  while (total > 0) {
    const avail = Object.keys(left).filter(l => left[l] > 0);
    let options = avail.filter(l => l !== out.at(-1) && l !== out.at(-2));
    if (!options.length) options = avail.filter(l => l !== out.at(-1));
    if (!options.length) options = avail;
    // a letter with too many copies left must be placed now, or two copies would end up side by side
    const urgent = avail.filter(l => l !== out.at(-1) && left[l] * 2 > total);
    if (urgent.length) options = urgent;
    let r = Math.random() * options.reduce((sum, l) => sum + left[l], 0), pick = options[0];
    for (const l of options) { r -= left[l]; if (r <= 0) { pick = l; break; } }
    out.push(pick); left[pick]--; total--;
  }
  return out;
}
function buildQueue() {
  const counts = {};
  round.note = "";
  let order = practice.order;
  if (order === "hard" && !hard.size) { order = "smart"; round.note = "No letters marked as hard yet, so using Smart order. Press “I find this hard” on any letter."; }
  if (order === "order") queue = ORDER.slice();
  else {
    if (order === "hard") for (const l of hard) counts[l] = hard.size === 1 ? 1 : 2;
    else if (order === "random") ORDER.forEach(l => { counts[l] = 1; });
    else {  // smart: hard letters 3×, letters with mistakes 2×, new ones 1×, mastered ones skipped
      for (const l of ORDER) counts[l] = hard.has(l) ? 3 : struggled(l) ? 2 : mastered(l) ? 0 : 1;
      if (!Object.values(counts).some(Boolean)) { ORDER.forEach(l => { counts[l] = 1; }); round.note = "You have mastered every letter – here is a full review round."; }
    }
    queue = spread(counts);
  }
  round.total = queue.length;
}
function pickNext() {
  if (!queue.length) { if (round.total) practice.newRound = true; buildQueue(); }
  let i = queue.findIndex(l => l !== practice.target);
  if (i < 0) i = 0;
  return queue.splice(i, 1)[0];
}
function showRound() {
  $("prRound").innerHTML = round.total ? `Round <b>${Math.min(round.total - queue.length, round.total)}</b> of <b>${round.total}</b>` : "";
}
function setFeedback(kind, msg) {
  if (kind) $("stage").dataset.fb = kind; else delete $("stage").dataset.fb;
  $("prFeedback").classList.toggle("ok", kind === "ok");
  $("prFeedback").classList.toggle("bad", kind === "bad");
  $("prMsg").textContent = msg;
}
function setTarget(letter) {
  clearTimeout(practice.nextTimer);
  practice.target = letter; practice.startedAt = null; practice.done = false;
  $("prLetter").textContent = letter;
  $("prImg").src = `signs/${letter}.png`;
  $("prImg").alt = `Picture of the hand shape for ${letter}`;
  $("prTip").textContent = TIPS[letter];
  $("prHard").setAttribute("aria-pressed", hard.has(letter));
  $("prHard").firstElementChild.textContent = hard.has(letter) ? "★" : "☆";
  $("prHardText").textContent = hard.has(letter) ? "Marked as hard" : "I find this hard";
  const motion = letter === "J" || letter === "Z";
  const how = !running ? "Start the camera, then sign this letter."
    : motion ? `Draw ${letter} in the air – it is recognised from the movement.` : "Make this hand shape and hold it still.";
  if (practice.newRound) { practice.newRound = false; setFeedback("ok", "🎉 Round complete! A new round has started. " + how); }
  else setFeedback("", round.note ? round.note + " " + how : how);
  round.note = "";
  showRound();
  $("prSee").textContent = "–"; $("prSeeConf").textContent = ""; $("prHold").style.width = "0%";
  document.querySelectorAll("#prPicker button").forEach(b => b.setAttribute("aria-pressed", b.dataset.letter === letter));
  if (mode === "practice") announce(`Sign the letter ${letter}`);
}
function practiceResult(letter, now) {
  const t = practice.target;
  if (!t || practice.done) return;
  if ((t === "J" || t === "Z") && letter !== "J" && letter !== "Z") return;  // the starting shape of J or Z is not a mistake
  const ms = now - (practice.startedAt ?? now);
  practice.tries++;
  recordPractice(t, letter, ms);
  if (letter === t) {
    practice.ok++; practice.streak++; practice.timeSum += ms; practice.done = true;
    setFeedback("ok", `✓ Correct! That's ${t} (${secs(ms)}). Next letter coming…`);
    announce(`Correct, ${t}`);
    practice.nextTimer = setTimeout(() => { if (practice.target === t && mode === "practice") setTarget(pickNext()); }, 1800);
  } else {
    practice.streak = 0; practice.lastWrong = letter;
    setFeedback("bad", `That looks like ${letter}, not ${t}. ${TIPS[t]}`);
    announce(`That looks like ${letter}, not ${t}`);
  }
  $("prOk").textContent = practice.ok; $("prTries").textContent = practice.tries; $("prStreak").textContent = practice.streak;
  $("prAvg").textContent = practice.ok ? secs(practice.timeSum / practice.ok) : "–";
}
for (const letter of ORDER) {
  const b = document.createElement("button");
  b.textContent = letter; b.dataset.letter = letter; b.setAttribute("aria-pressed", "false");
  b.onclick = () => setTarget(letter);
  $("prPicker").append(b);
}
$("prNext").onclick = () => {
  // skipped without getting it right: it comes back a few letters later in this round
  if (practice.target && !practice.done && practice.order !== "order") { queue.splice(Math.min(3, queue.length), 0, practice.target); round.total++; }
  setTarget(pickNext());
};
$("prAgain").onclick = () => setTarget(practice.target);
$("prOrder").value = practice.order;
$("prOrder").onchange = e => {
  practice.order = e.target.value; store.set("signspeak-order", practice.order);
  queue = []; round.total = 0;
  setTarget(pickNext());
};
$("prHard").onclick = () => {
  const l = practice.target;
  if (!l) return;
  if (hard.has(l)) {
    hard.delete(l);
    queue = queue.filter(x => x !== l);  // back to normal: no extra copies
    announce(`${l} is no longer marked as hard`);
  } else {
    hard.add(l);
    for (let k = 0; k < 2; k++) queue.splice(Math.min(queue.length, 2 + Math.floor(Math.random() * Math.max(1, queue.length - 1))), 0, l);  // two extra goes later in this round
    round.total += 2;
    announce(`${l} marked as hard. It will come up more often.`);
  }
  saveHard(); markPicker();
  $("prHard").setAttribute("aria-pressed", hard.has(l));
  $("prHard").firstElementChild.textContent = hard.has(l) ? "★" : "☆";
  $("prHardText").textContent = hard.has(l) ? "Marked as hard" : "I find this hard";
  showRound();
};

/* ---------- phones and tablets ---------- */
function syncCompact() {
  $("stage").classList.toggle("on", running);
  $("touchBar").classList.toggle("on", running && mode === "translate");
}
$("tbUndo").onclick = undo;
$("tbDel").onclick = deleteLetter;
$("tbSpace").onclick = () => $("spaceBtn").click();
$("tbSpeak").onclick = toggleSpeak;

renderStats();
renderHistory();
syncUndo();
load();
