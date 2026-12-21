/* SignSpeak AI – languages
 *
 * The pages are written in English. This script translates every piece of text on the page,
 * including messages the app shows while it runs ("Hold steady…"), by watching the page for changes.
 * Each language lives in its own small file, docs/lang/<code>.js, loaded only when it is chosen:
 *   I18N.add("es", { 1: "Traductor", 2: "Práctica", ... })
 * The numbers are the English texts below. Texts with {1}, {2} contain letters or numbers that are
 * filled in; {n*} means that piece is translated too. Anything without a translation stays in English.
 * To add a language: add it to LANGS (and RTL if it is written right to left) and create lang/<code>.js.
 */
(function () {
  const LANGS = [["en", "English"], ["zh", "中文"], ["hi", "हिन्दी"], ["es", "Español"], ["ar", "العربية"], ["fr", "Français"],
    ["bn", "বাংলা"], ["pt", "Português"], ["ru", "Русский"], ["id", "Bahasa Indonesia"], ["ur", "اردو"], ["uz", "O'zbekcha"]];
  const RTL = new Set(["ar", "ur"]);
  const EN = {
    1: "Fingerspell",
    2: "Practice",
    3: "Sign Guide",
    4: "History",
    5: "Statistics",
    6: "Settings",
    7: "About",
    8: "YOUR HANDS. OUR AI.",
    9: "Skip to the app",
    10: "Sections",
    11: "Theme",
    12: "SignSpeak AI logo",
    13: "Language",
    14: "Help train the AI",
    15: "It has learned from only a few people so far.",
    16: "Record your signs",
    17: "so it works for more people.",
    18: "Sign it.",
    19: "Hear it.",
    20: "Learn the ASL fingerspelling alphabet with instant feedback, then spell words and hear them spoken.",
    21: "Dark",
    22: "Light",
    23: "Live Camera",
    24: "Camera off",
    25: "Camera active",
    26: "Turn off camera",
    27: "Start camera",
    28: "Starting camera…",
    29: "Try again",
    30: "try again",
    31: "Your video stays on your device. Nothing is uploaded.",
    32: "Your camera picture",
    33: "Confidence:",
    34: "Low confidence – make the shape clearer",
    35: "Camera is off. Your sentence is kept.",
    36: "Camera off. Your sentence is kept.",
    37: "Camera is off – press “Start camera” to continue",
    38: "Camera on. Show your hand to the camera.",
    39: "The AI failed to load. Check your internet connection and refresh the page.",
    40: "The AI failed to load – check your internet connection and refresh the page.",
    41: "Camera permission was denied",
    42: "The app needs your camera to see your hands. To allow it:",
    43: "Click the camera icon or the lock at the left of the address bar.",
    44: "Choose “Allow” for the camera.",
    45: "Reload the page and press “Start camera”.",
    46: "No camera found",
    47: "Connect a webcam, or check that your laptop camera is switched on, then press “Try again”.",
    48: "The camera is busy",
    49: "Another app (Zoom, Teams, the Camera app…) is using it. Close that app, then press “Try again”.",
    50: "The camera was disconnected",
    51: "Check the cable or connection, then press “Try again”.",
    52: "The camera is unavailable",
    53: "The camera is unavailable in this browser",
    54: "Open the page in Chrome or Edge, using the https:// link.",
    55: "Something stopped the camera from starting. Reload the page and try again.",
    56: "Part of your hand is outside the camera",
    57: "Move your hand towards the middle, or sit a little further back.",
    58: "The lighting is poor",
    59: "It is too dark to see your hand well. Turn on a light or face a window.",
    60: "Too much light behind you",
    61: "Bright light behind your hand hides it. Turn so the light falls on your hand.",
    62: "Fingerspelling",
    63: "Mode",
    64: "Spell",
    65: "Press “Start camera” to begin",
    66: "Show your hand to the camera",
    67: "Hold steady…",
    68: "Letter recognised – lower your hand for the next one",
    69: "Not sure – make the hand shape clearly and hold still",
    70: "Keep your hands down to finish the word…",
    71: "Keep your hands down to hear the whole sentence…",
    72: "Hold:",
    73: "Word complete:",
    74: "Sentence complete:",
    75: "Spoken aloud · next word starts now",
    76: "Spoken aloud · keep your hands down to hear the whole sentence",
    77: "Read aloud · sign the next sentence",
    78: "Sentence Builder",
    79: "Signed letters appear here…",
    80: "Sentence is empty. Press Enter to type.",
    81: "Undo",
    82: "Redo",
    83: "Add space",
    84: "Delete letter",
    85: "Replay last sentence",
    86: "Added",
    87: ". Wrong letter?",
    88: "Speak",
    89: "Stop",
    90: "Speak sentence",
    91: "Stop speaking",
    92: "Clear",
    93: "Delete",
    94: "Space",
    95: "Lower your hands for 1.5 seconds to finish a word. Keep them down for 4 seconds to finish the sentence: it is read aloud as a whole. Click the sentence to type in it. Keys: Space speaks, Backspace deletes, Ctrl+Z undoes.",
    96: "Deleted",
    97: "Stopped",
    98: "Copied",
    99: "Practice mode",
    100: "Spell mode",
    101: "Sign this letter",
    102: "I find this hard",
    103: "Marked as hard",
    104: "I see",
    105: "Correct",
    106: "of",
    107: "Streak",
    108: "Average time",
    109: "Round",
    110: "Next letter →",
    111: "Choose a letter",
    112: "Order",
    113: "Smart mix",
    114: "Only hard letters",
    115: "Random",
    116: "A to Z",
    117: "Letters to practise",
    118: "got right before ·",
    119: "marked hard.",
    120: "shows hard letters 3× as often and skips letters you have mastered; no letter repeats until the round is over.",
    121: "Start the camera, then sign this letter.",
    122: "Make this hand shape and hold it still.",
    123: "No letters marked as hard yet, so using Smart order. Press “I find this hard” on any letter.",
    124: "You have mastered every letter – here is a full review round.",
    125: "Sign Language Guide",
    126: "View all 26 →",
    127: "Show fewer ←",
    128: "Tap a letter to see how to make it. Copy the hand in the picture: the palm faces the camera for most letters, but not for G, H, P and Q.",
    129: "Voice",
    130: "Default voice",
    131: "Natural voices",
    132: "Basic voices",
    133: "Only basic voices are available right now. The natural voices come from the internet: check your connection, then",
    134: ". If they still don’t appear, close and reopen the browser (Edge has the most natural voices).",
    135: "Speaking speed",
    136: "Camera source",
    137: "Default camera",
    138: "Confidence threshold",
    139: "Hold time per letter",
    140: "Say each letter",
    141: "Dark mode",
    142: "Clear all",
    143: "Saved sentences",
    144: "Sentences you finish or speak are saved here, only on this device (the last 50).",
    145: "No sentences yet. Finished sentences and everything you speak will appear here.",
    146: "Replay",
    147: "Copy",
    148: "just now",
    149: "Sentence deleted",
    150: "History cleared",
    151: "Delete all saved sentences?",
    152: "Reset",
    153: "letters recognised",
    154: "average confidence",
    155: "average time per letter",
    156: "corrected by you",
    157: "practice accuracy",
    158: "Letters to work on",
    159: "All letters",
    160: "Statistics for every letter",
    161: "Letter",
    162: "Recognised",
    163: "Avg confidence",
    164: "Avg time",
    165: "Corrected",
    166: "Unsure",
    167: "Time",
    168: "Practise",
    169: "No data yet.",
    170: "No problem letters so far.",
    171: "No data yet. Sign some letters, or try Practice mode.",
    172: "Kept only on this device.",
    173: "runs from when you start a hand shape until the letter is added, including the hold time.",
    174: "counts signed letters you removed within 15 seconds – a sign the AI misread them.",
    175: "counts low-confidence moments by the AI’s best guess. Practice shows real mix-ups, because there the right answer is known.",
    176: "Model test results →",
    177: "Reset all statistics? This cannot be undone.",
    178: "Statistics reset",
    179: "1. See the hand",
    180: "2. Read the letter",
    181: "3. Speak it",
    182: "MediaPipe finds 21 points on each hand in every camera frame. One or two hands can sign at once.",
    183: "A small neural network, trained on recorded examples, picks the letter. J and Z are recognised from their movement.",
    184: "Letters build words. When you lower your hands, the word is spoken with your browser’s most natural voice.",
    185: "Having trouble?",
    186: "Check that a webcam is connected and switched on. Close other apps that use it (Zoom, Teams, the Camera app), then press “Try again”. If you have several cameras, pick one in Settings.",
    187: "Click the camera icon (or the lock) at the left of the address bar, choose “Allow” for the camera, then reload the page. On Windows, also check Settings → Privacy & security → Camera.",
    188: "Part of your hand is outside the picture",
    189: "Letters are only read when the whole hand is visible. Move your hand towards the middle of the camera, or sit a little further back.",
    190: "The AI is not sure about a letter",
    191: "The confidence bar stays low and nothing is added. Make the hand shape clearly, hold it still for half a second, and compare it with the Sign Guide.",
    192: "Face a window or a lamp, so the light falls on your hand, not behind it. A plain background behind your hand also helps.",
    193: "Text is too small",
    194: "Press Ctrl and + (Cmd and + on a Mac) to make everything bigger, up to 200%. The layout adjusts. Ctrl and 0 resets it.",
    195: "Using only a keyboard or a screen reader",
    196: "Press Tab to move between controls; a blue outline shows where you are. Space speaks the sentence, Backspace deletes a letter, Ctrl+Z undoes. New letters, finished words and warnings are announced.",
    197: "A wrong letter was added",
    198: "Press “Undo” under the sentence, “Delete letter”, Ctrl+Z or Backspace – it works even after the word was spoken. Then sign the right letter. Nothing is spoken again until you sign. Press “Stop” (or Esc) to stop the voice.",
    199: "Help the AI work for everyone:",
    200: "it has learned from only a few people’s hands so far.",
    201: "Record your signs (about 6 minutes, no video saved)",
    202: "Do you use sign language?",
    203: "This app was made by a learner, and your experience matters more than our guesses. Please tell us what works, what doesn’t, and what you would need:",
    204: "send feedback on GitHub",
    205: "Private by design: the video never leaves your device, and the page loads nothing from other servers. Speech uses your browser’s voices: some of them (and “Listen to reply”) work online, so in Chrome or Edge the text or audio goes to Google or Microsoft. The AI has learned from only a few people, so it works best in good light with a plain background; a new person can expect about 9 in 10 letters to be read right. Works best in Chrome or Edge. Sign pictures: most are AI-generated; M, N, P and T are public-domain drawings from wpclipart.com via Wikimedia Commons.",
    206: "How it works: architecture, data and results",
    207: "Source code on GitHub",
    208: "Make a fist. Rest your thumb against the side of your index finger.",
    209: "Flat hand, fingers together pointing up. Fold your thumb across your palm.",
    210: "Curve your fingers and thumb into a C, as if holding a cup.",
    211: "Index finger up. The other fingers touch your thumb in a small circle.",
    212: "Bend all four fingertips down onto your thumb, which lies across your palm.",
    213: "The OK sign: thumb and index finger touch, the other three fingers up.",
    214: "Hand on its side: index finger and thumb point sideways, parallel, like a small beak. Your palm faces you, not the camera.",
    215: "Hand on its side: index and middle fingers together, pointing sideways. Your palm faces you, not the camera.",
    216: "Make a fist with only your little finger up.",
    217: "Make an I, then draw a J in the air with your little finger: down, then curve.",
    218: "Peace sign with your thumb tip touching the middle finger between them.",
    219: "Index finger up and thumb out to the side, like the letter L.",
    220: "Fist with your thumb tucked under your first three fingers.",
    221: "Fist with your thumb tucked under your first two fingers.",
    222: "Touch all your fingertips to your thumb to make an O.",
    223: "Make a K, then turn it so your fingers point down. Your palm faces down, not the camera.",
    224: "Make a G, then turn it so your finger and thumb point down. Your palm faces down, not the camera.",
    225: "Cross your middle finger over your index finger, both up.",
    226: "Fist with your thumb across the front of your fingers.",
    227: "Fist with your thumb tucked between your index and middle fingers.",
    228: "Index and middle fingers up and pressed together.",
    229: "The peace sign: index and middle fingers up and apart.",
    230: "Index, middle and ring fingers up and spread apart.",
    231: "Fist with your index finger raised and bent like a hook.",
    232: "Thumb and little finger out, the other fingers curled.",
    233: "Point with your index finger and draw a Z in the air: across, diagonally back, across.",
    234: "Open the app",
    235: "Help train SignSpeak AI",
    236: "SignSpeak AI has learned from only a few people’s hands so far, so it makes more mistakes with new people. By recording the ASL alphabet with your hands (about 6 minutes), you help it work for everyone.",
    237: "How it works, step by step",
    238: "Walkthrough watched",
    239: "Go to step",
    240: "Previous step",
    241: "Next step",
    242: "⏸ Pause",
    243: "▶ Play",
    244: "I agree",
    245: "Continue",
    246: "✓ Watched – Continue",
    247: "Watch all 6 steps to continue – or tap → to go through them faster.",
    248: "Great – you know how it works.",
    249: "You have been here before – you can continue straight away.",
    250: "Read and agree",
    251: "Check what is saved (only hand-point numbers, never video) and tick “I agree”. Then answer three quick questions.",
    252: "Show one hand",
    253: "Use a plain background and good light. Keep your whole hand in the picture until it says “Hand found – ready”.",
    254: "Press Record",
    255: "Look at the picture of the letter, make the same hand shape, then press Record. A 3-2-1 countdown starts.",
    256: "Hold the sign for 4 seconds",
    257: "Keep the shape, and move your hand a little: closer, further, slightly tilted. This teaches the AI many views.",
    258: "J and Z: draw in the air",
    259: "These two letters move. Draw the letter in the air during recording – 5 tries each.",
    260: "Send your file",
    261: "At the end tap “Send file” (Telegram, email…) or “Save my data file”, and send it to the person who gave you the link.",
    262: "Before you start",
    263: "What is saved",
    264: "What is never saved",
    265: "21 points on your hand for each camera frame – just numbers (positions), like a stick figure",
    266: "Which letter you were signing",
    267: "An anonymous code (like P-7K3F), your dominant hand and your signing experience",
    268: "The device type (phone or computer) and the date",
    269: "No video and no photos – the camera picture never leaves your device",
    270: "No name, email or face",
    271: "Nothing is uploaded automatically: at the end",
    272: "you",
    273: "decide whether to send your file",
    274: "Your file will be used only to train and test SignSpeak AI, a student learning project. The hand-point numbers may be published in the project’s open dataset on GitHub, together with your anonymous code. You can stop at any time, and you can ask for your data to be removed by quoting your code.",
    275: "I have read this and agree to share my hand-point data for this project. I am 16 or older, or a parent/guardian agrees.",
    276: "Back",
    277: "A few questions",
    278: "Your anonymous code",
    279: "Keep this code if you ever want your data removed. If the organiser gave you a code, type it here.",
    280: "Which hand will you sign with?",
    281: "Right hand",
    282: "Left hand",
    283: "Your experience with sign language",
    284: "None – I am just following the pictures",
    285: "I am learning sign language",
    286: "I sign fluently (hearing)",
    287: "I am Deaf or hard of hearing and sign",
    288: "I prefer not to say",
    289: "Prefer not to say",
    290: "Age group",
    291: "(optional)",
    292: "under 16 (with guardian)",
    293: "Start recording",
    294: "Camera",
    295: "Your camera picture (not saved)",
    296: "Plain background and good light help. Keep your whole hand in the picture. Only one hand at a time.",
    297: "● Record",
    298: "● Record again",
    299: "Skip",
    300: "Next →",
    301: "Jump to a letter",
    302: "Finish and get my file",
    303: "Thank you!",
    304: "Send file (Telegram, email…)",
    305: "Save my data file",
    306: "Record more letters",
    307: "Send the file (",
    308: ") to the person who gave you this link, for example by Telegram or email. Your anonymous code:",
    309: "Delete my recording from this browser",
    310: "Hand found – ready",
    311: "No hand seen – show your hand",
    312: "Two hands seen – show only one",
    313: "Move your hand closer",
    314: "Get ready…",
    315: "Recording…",
    316: "Draw J in the air",
    317: "Recording B – hold it",
    318: "Send file",
    319: "Your hand was not seen clearly enough. Please try again.",
    320: "All letters done! Press “Finish and get my file”.",
    321: "Camera blocked – allow it in the address bar and reload",
    322: "Camera not available – close other camera apps and reload",
    323: "The hand tracker could not load – check your internet and reload the page",
    324: "Saved to your Downloads folder (on iPhone: the Files app → Downloads). Now send that file.",
    325: "If nothing was saved: this app's built-in browser blocks downloads. Use “Send file” instead, or open this page in Chrome or Safari (⋮ → Open in browser) – your recording is kept only in this browser, so send it from here if you can.",
    326: "✓ Sent. Thank you!",
    327: "Sharing didn’t work here. Use “Save my data file”, then send the saved file.",
    328: "Delete your recording from this browser? Download or share the file first if you want to send it.",
    329: "). Continue to carry on where you stopped.",
    330: "Camera is on. The AI is still loading… {1}%",
    331: "You can start the camera now. The AI is loading in the background… {1}%",
    332: "Camera on – loading the hand tracker… {1}%",
    333: "Low confidence ({1}) – make the shape clearer and hold still",
    334: "Low confidence. Maybe {1}. Make the shape clearer.",
    335: "Not sure – maybe “{1}”? Make the shape clearly and hold still",
    336: "Word complete: {1}",
    337: "Sentence complete: {1}",
    338: "Added {1}",
    339: "Deleted {1}",
    340: "Correct, {1}",
    341: "Sign the letter {1}",
    342: "Sign: {1}",
    343: "Letter {1}",
    344: "Picture of the hand shape for {1}",
    345: "Draw {1} in the air – it is recognised from the movement.",
    346: "✓ Correct! That's {1} ({2} s). Next letter coming…",
    347: "✓ Correct! That's {1}",
    348: "That looks like {1}, not {2}. {3*}",
    349: "That looks like {1}, not {2}",
    350: "✗ That looks like {1}. Sign {2}",
    351: "🎉 Round complete! A new round has started. {1*}",
    352: "No letters marked as hard yet, so using Smart order. Press “I find this hard” on any letter. {1*}",
    353: "You have mastered every letter – here is a full review round. {1*}",
    354: "{1} marked as hard. It will come up more often.",
    355: "{1} is no longer marked as hard",
    356: "Practise {1}",
    357: "Practise {1}, got right before",
    358: "Practise {1}, marked hard",
    359: "Practise {1}, got right before, marked hard",
    360: "practice {1} of {2} correct, mistaken for {3}",
    361: "corrected {1}×",
    362: "AI unsure {1}×",
    363: "{1} min ago",
    364: "today {1}",
    365: "Replay: {1}",
    366: "Copy: {1}",
    367: "Delete: {1}",
    368: "Say again: {1}",
    369: "Sentence: {1}. Press Enter to edit.",
    370: "Step {1} of {2}",
    371: "Step {1}: {2*}",
    372: "Continue ({1} of {2} steps watched)",
    373: "{1} of {2} letters done",
    374: "Movement letter · try {1} of {2}",
    375: "Press Record. After the countdown, draw {1} in the air ({2} seconds).",
    376: "Press Record. After the countdown, hold the sign for {1} seconds and move your hand a little (closer, further, slightly tilted).",
    377: "Recording – draw {1} now",
    378: "Recording – hold {1}",
    379: "Recording {1} – {2} s",
    380: "✓ Saved {1} samples of {2}.",
    381: "Saved try {1} of {2}.",
    382: "Saved try {1} of {2}. Press Record for the next try.",
    383: "Saved try {1} of {2}. Done!",
    384: "Only {1} good frames – keep your whole hand in the picture and try again.",
    385: "You recorded {1} of 24 hand shapes ({2} samples) and {3} of 10 movement tries. Now send your file – that is the step that actually helps.",
    386: "You already recorded {1} of {2} letters in this browser (code",
    387: "{1}, recorded",
    388: "{1}, skipped",
    389: "Did you mean:",
    390: "Keep my word",
    391: "Replace with {1}",
    392: "Changed to {1}",
    393: "Their reply",
    394: "Listen to reply",
    395: "Stop listening",
    396: "Press “Listen to reply” and let the other person speak. Their words appear here in large text.",
    397: "Listening… ask the other person to speak.",
    398: "Speech recognition is not supported in this browser. Try Chrome, Edge or Safari.",
    399: "Microphone permission denied. Allow the microphone in your browser settings.",
    400: "Could not hear the reply. Check your internet connection and microphone, then try again.",
    401: "Reply",
    402: "signing speed, words per minute",
    403: "What it is – and what it is not:",
    404: "SignSpeak AI helps you learn and use the ASL fingerspelling alphabet. It reads the 26 letter hand shapes one at a time. It does not understand whole signs, facial expressions or sign-language grammar, and spelling every word is slower than typing, so it is not a replacement for sign language or an interpreter. Many Deaf communities use other sign languages and manual alphabets.",
    405: "Uses your browser’s speech recognition. In Chrome and Edge the audio is sent to Google or Microsoft to be turned into text.",
    406: "Signing speed is measured like typing speed: each word you sign is timed from its first letter until it is finished, and every 5 letters count as one word. For comparison, people type about 36 words per minute on a phone.",
    407: "Record another round on another day",
    408: "Start a new round? The letters are recorded again under the same code, so the model learns how your signs vary from day to day. Send the file from this round first.",
  };

  const base = (document.currentScript && document.currentScript.src || "").replace(/[^/]*$/, "");
  const packs = {};
  let lang = "en", wanted = "en", dict = new Map(), patterns = [], cache = new Map();

  /* ---------- the translator ---------- */
  const escape = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  function build() {
    dict = new Map(); patterns = []; cache = new Map();
    const pack = packs[lang];
    if (lang === "en" || !pack) return;
    for (const id in EN) {
      const en = EN[id], tr = pack[id];
      if (!tr) continue;
      if (/\{\d+\*?\}/.test(en)) {
        const slots = [];
        const re = new RegExp("^" + en.split(/(\{\d+\*?\})/).map(part => {
          const m = part.match(/^\{(\d+)(\*?)\}$/);
          if (m) { slots.push([m[1], !!m[2]]); return "(.+?)"; }
          return escape(part);
        }).join("") + "$");
        patterns.push({ re, slots, tr, size: en.replace(/\{\d+\*?\}/g, "").length });
      } else dict.set(en, tr);
    }
    patterns.sort((a, b) => b.size - a.size);  // the most specific texts first
  }
  function translate(text) {
    if (lang === "en" || !text) return text;
    if (cache.has(text)) return cache.get(text);
    const lead = text.match(/^\s*/)[0], tail = text.match(/\s*$/)[0], core = text.trim();
    let out = core;
    if (!core) out = core;
    else if (dict.has(core)) out = dict.get(core);
    else {
      let done = false;
      for (const p of patterns) {
        const m = core.match(p.re);
        if (!m) continue;
        const vals = {};
        p.slots.forEach(([n, again], i) => { vals[n] = again ? translate(m[i + 1]) : m[i + 1]; });
        out = p.tr.replace(/\{(\d+)\*?\}/g, (_, n) => vals[n] ?? "");
        done = true; break;
      }
      const tip = !done && core.match(/^([A-Z]): (.+)$/);           // "A: Make a fist…" in the sign guide
      if (tip) { out = `${tip[1]}: ${translate(tip[2])}`; done = true; }
      if (!done && core.includes(" · ")) out = core.split(" · ").map(translate).join(" · ");
    }
    const result = core ? lead + out + tail : text;
    if (cache.size < 5000) cache.set(text, result);
    return result;
  }

  /* ---------- watching the page: remember the English of every text so switching always works ---------- */
  const shown = new WeakMap(), attrs = new WeakMap();
  const ATTRS = ["aria-label", "title", "placeholder", "label", "alt"];
  const skip = node => { const el = node.nodeType === 1 ? node : node.parentElement; return !el || el.closest("script,style,[data-no-i18n]"); };
  function doText(node) {
    if (skip(node)) return;
    const rec = shown.get(node);
    const src = rec && node.data === rec.out ? rec.src : node.data;
    const out = translate(src);
    shown.set(node, { src, out });
    if (node.data !== out) node.data = out;
  }
  function doAttrs(el) {
    if (skip(el)) return;
    let recs = attrs.get(el);
    for (const a of ATTRS) {
      if (!el.hasAttribute(a)) continue;
      const v = el.getAttribute(a), rec = recs && recs[a];
      const src = rec && v === rec.out ? rec.src : v, out = translate(src);
      if (!recs) { recs = {}; attrs.set(el, recs); }
      recs[a] = { src, out };
      if (v !== out) el.setAttribute(a, out);
    }
  }
  function walk(root) {
    if (root.nodeType === 3) return doText(root);
    if (root.nodeType !== 1) return;
    doAttrs(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = w.nextNode(); n; n = w.nextNode()) n.nodeType === 3 ? doText(n) : doAttrs(n);
  }
  new MutationObserver(list => {
    for (const r of list) {
      if (r.type === "characterData") doText(r.target);
      else if (r.type === "attributes") doAttrs(r.target);
      else r.addedNodes.forEach(walk);
    }
  }).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });

  /* ---------- choosing a language ---------- */
  const known = code => LANGS.some(l => l[0] === code);
  function initial() {
    try { const saved = localStorage.getItem("lang"); if (known(saved)) return saved; } catch {}
    for (const p of navigator.languages || [navigator.language || "en"]) {
      let code = (p || "").slice(0, 2).toLowerCase();
      if (code === "in") code = "id";
      if (known(code)) return code;
    }
    return "en";
  }
  function apply(code) {
    lang = code;
    build();
    document.documentElement.lang = lang;
    document.documentElement.dir = RTL.has(lang) ? "rtl" : "ltr";
    document.querySelectorAll("select.lang-select").forEach(s => { s.value = lang; });
    walk(document.body);
    document.documentElement.classList.remove("i18n-wait");
  }
  function setLang(code, save) {
    if (!known(code)) code = "en";
    wanted = code;
    if (save) { try { localStorage.setItem("lang", code); } catch {} }
    if (code === "en" || packs[code]) return apply(code);
    const s = document.createElement("script");   // download this language's file only now
    s.src = `${base}lang/${code}.js`;
    s.onerror = () => { if (wanted === code) apply("en"); };
    document.head.append(s);
  }
  function addPickers() {
    document.querySelectorAll("[data-lang-slot]").forEach(slot => {
      if (slot.querySelector("select")) return;
      const label = document.createElement("label");
      label.className = "lang-pick";
      label.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>';
      const sel = document.createElement("select");
      sel.className = "lang-select";
      sel.setAttribute("aria-label", "Language");
      for (const [code, name] of LANGS) {
        const o = document.createElement("option");
        o.value = code; o.textContent = name; o.lang = code; o.setAttribute("data-no-i18n", "");
        sel.append(o);
      }
      sel.onchange = () => setLang(sel.value, true);
      label.append(sel);
      slot.append(label);
    });
  }

  window.I18N = {
    t: text => translate(text),
    get english() { return EN; },
    get lang() { return lang; },
    setLang: code => setLang(code, true),
    add(code, pack) { packs[code] = pack; if (wanted === code) apply(code); },
  };
  addPickers();
  setLang(initial(), false);
})();
