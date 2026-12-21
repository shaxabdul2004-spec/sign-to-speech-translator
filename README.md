<p align="center"><img src="docs/logo.svg" width="96" alt="SignSpeak AI logo"></p>

<h1 align="center">SignSpeak AI</h1>
<p align="center"><b>Your hands. Our AI.</b><br>An ASL fingerspelling tutor with speech output, in the browser.</p>

<p align="center">
  <a href="https://shaxabdul2004-spec.github.io/sign-to-speech-translator/"><b>Open the app</b></a> ·
  <a href="https://shaxabdul2004-spec.github.io/sign-to-speech-translator/project.html"><b>Project page</b></a> ·
  <a href="#results">Results</a> ·
  <a href="#known-limitations">Limitations</a> ·
  <a href="#design-decisions">Design decisions</a> ·
  <a href="REPORT.md">Technical write-up</a> ·
  <a href="MODEL_CARD.md">Model card</a> ·
  <a href="DATASHEET.md">Datasheet</a>
</p>
<p align="center"><a href="https://github.com/shaxabdul2004-spec/sign-to-speech-translator/actions/workflows/tests.yml"><img src="https://github.com/shaxabdul2004-spec/sign-to-speech-translator/actions/workflows/tests.yml/badge.svg" alt="Automated tests"></a></p>

<p align="center"><img src="docs/demo.gif" width="800" alt="Demo: the app tracks a hand, recognises H, E and Y, and completes the word HEY"></p>
<p align="center"><sub>Real recording of the live app spelling <b>HEY</b>. The camera is fed the sign-guide photos automatically (<code>record_demo.py</code>), so the demo can be re-made after every change.</sub></p>

## What it is – and what it is not

SignSpeak AI reads the **26 letters of the American Sign Language (ASL) manual alphabet** from a webcam, one letter at a time. In **Practice** mode it shows a letter and tells you whether your hand shape is right. In **Spell** mode the letters become words, which are spoken aloud. Everything runs on your device.

It is **not a sign-language translator.** Deaf people mostly communicate with whole-word signs, facial expressions and grammar, which this app does not understand, and spelling every word is slower than typing (see [Speed](#speed)). It is best for **learning fingerspelling** (for example, for family and friends of Deaf people) and for spelling names and short words. It is also ASL-only: many Deaf communities use other sign languages and manual alphabets. In Uzbekistan, where this project was made, Deaf people mostly use a sign language from the Russian family.

<sub>The repository is still called `sign-to-speech-translator` because renaming it would break the links volunteers already use.</sub>

## Results

| Test | Held back for testing | Accuracy (share of frames read right) |
|---|---|---|
| **New person** (the headline) | one whole person, for each of 4 people | **90.2%** on average, worst person 78.2%; **7 person–letter pairs fail completely** |
| Camera-shape fix | test 1 without and with the correction for upright phone pictures | 90.2% → 90.2% |
| More people helps | each volunteer: owner-only model vs. everyone-else model | 84.5% → **94.2%** |
| New take, known person | whole takes of the owner's 9 letters that were recorded more than once | 95.6% (worst take 23.5%) |
| Random frames (inflated) | a random 20% of frames | 99.5% |
| J and Z | 23 recorded movement tries (the rules were tuned on most of them) | 22 of 23 caught, 0 mix-ups |
| Speed limit | a fake camera that changes hand shape instantly | 8.7 words per minute (phone typing: about 36) |

**How to read this:** on average a new person gets about 9 in 10 frames right, but **the average hides total failures**. A new user does not get random mistakes; some letters simply do not work for them: P-OWNER: G, P, U, X; P-FE8D: P, Q; P01: D. The evidence is also small: 4 people, about 109 separate recordings, nobody fluent in ASL, and no tests with Deaf users yet (see [Known limitations](#known-limitations)). Details: [Evaluation](#evaluation) and the [project page](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/project.html#results).

## Features

- **Practice mode:** sign the letter shown and get instant feedback ("That looks like N, not M" plus a tip). Rounds have no repeats, letters marked "I find this hard" come up 3× as often, and mastered letters are skipped
- **Spell mode:** all **26 letters** (24 hand shapes, plus **J** and **Z** from movement), one or two hands, left or right hand. Finished words are spoken; the whole sentence is read when the hands are lowered for 4 seconds
- **"Did you mean…?":** after each word, if it is not one of 8,000 common English words, the app offers the closest real words (HELLP → HELP, YOV → YOU). Letters the model often mixes up (U/V, P/X, G/X…, from the evaluation) count as near misses, and a missing double letter (HELO → HELLO) is cheap, because signing the same letter twice is hard
- **Their reply:** "Listen to reply" shows the other person's speech as large text, so a deaf user can read the answer
- **Statistics:** letters recognised, confidence, time per letter, letters you corrected, practice accuracy, **signing speed in words per minute**, and "letters to work on"; stored only on the device
- **History** of sentences, with replay, copy and delete
- Sentence builder with undo/redo, editing and replay; confidence meter with adjustable threshold and hold time
- Clear recovery messages for: camera missing, busy or disconnected; permission denied; hand outside the picture; poor lighting
- **12 languages:** English, 中文, हिन्दी, Español, العربية, Français, বাংলা, Português, Русский, Bahasa Indonesia, اردو and O'zbekcha, chosen from the device language; right-to-left layout for Arabic and Urdu
- Fast start on slow phones: the camera turns on at once while the AI downloads in the background
- Accessibility: keyboard navigation, screen-reader announcements and high-contrast support

## Screenshots

| Light theme | "Did you mean…?" |
|---|---|
| ![Light theme](docs/screenshots/app-light.png) | ![Did you mean](docs/screenshots/did-you-mean.png) |
| **Camera problem help** | **On a phone** |
| ![Permission denied](docs/screenshots/permission-denied.png) | <img src="docs/screenshots/phone.png" width="260" alt="The app on a phone"> |

Made from the real app by `make_screenshots.py`: the camera input is a photo of a hand fed in as a test camera, so the landmarks, letters and confidence values are real model output.

## How it works

```mermaid
flowchart LR
    A[Webcam frame] --> B[MediaPipe Hand Landmarker<br/>21 points per hand]
    B --> C[Normalise<br/>wrist = origin, scale to 1]
    C --> D[Neural network<br/>24 static letters]
    B --> E[Movement trail<br/>J and Z rules]
    D --> F[Decision logic<br/>confidence + hold time]
    E --> F
    F --> G[Words and sentences]
    G --> H[Speech]
```

1. **Camera:** frames come from `getUserMedia` (web) or OpenCV (desktop).
2. **Landmarks:** MediaPipe finds 21 points on each hand. The image itself is never used after this step.
3. **Features:** x and y of the 21 points (x multiplied by the picture's width / height, so a phone held upright gives the same shape as a laptop), made relative to the wrist and divided by the largest coordinate, so the hand's position in the frame and its distance from the camera don't matter.
4. **Letter model:** a small neural network picks one of 24 static letters. J and Z are drawn in the air, so they are detected from the movement of a fingertip (last 1.8 seconds for J, 3 seconds for Z).
5. **Decision logic:** a letter is added only if its probability is above the threshold (default 70%) and it stays the same for the hold time (default 0.5 s). Hands down for 1.5 s finishes a word; 4 s finishes the sentence.
6. **Speech:** the Web Speech API (web) or pyttsx3 (desktop).

**One model for both apps.** The web app and the desktop app use the same model file (`docs/model.json`) and the same J/Z rules. The web app runs them in JavaScript (`docs/core.js`), the desktop app in Python (`signmodel.py`, `motion.py`), and the automated tests check that both give the same answers.

| Layer | Web app | Desktop app |
|---|---|---|
| Language | HTML, CSS, JavaScript modules, no build step | Python 3.14 |
| Camera | `getUserMedia` | OpenCV |
| Hand tracking | MediaPipe Tasks Vision 0.10.14 (WebAssembly), served from this site | MediaPipe 1.2.3 (Tasks API) |
| Letter model | MLP from scikit-learn, saved as JSON, run in plain JavaScript | the same JSON, run with numpy |
| Speech | Web Speech API | pyttsx3 in a separate process, played with winsound |
| Tests | pytest + Playwright on GitHub Actions | pytest |
| Hosting | GitHub Pages | Local (Windows) |

## Model

| | |
|---|---|
| Input | 42 values: x and y of 21 landmarks, with x multiplied by the camera picture's width / height so the hand keeps its real shape. Depth (z) is left out because the browser's MediaPipe measures it differently. |
| Layers | 42 → 96 (ReLU) → 24 (softmax), 6,456 parameters, about 66 KB of JSON |
| Training | scikit-learn `MLPClassifier`, Adam optimiser, up to 1,500 iterations, on all 9,934 frames (109 takes) from 4 people, with x corrected for the camera's shape |
| Augmentation | each sample + 3 copies rotated ±20°, stretched 0.85–1.15× and jittered (σ = 0.004); then all mirrored, so left hands work too |

**J and Z: movement rules.** J: only the little finger is straight, and its tip draws a hook (down, then sideways) within 1.8 s. Z: the index finger points, and its tip goes across at least twice while moving down, within 3 s.

**False-letter protection:** detector confidence ≥ 0.6; hands smaller than 5% of the frame are ignored; a new hand must be visible for 0.3 s; hands touching the frame edge are not read.

## Data

The whole dataset is open, in [`data/`](data/): anonymous hand-point numbers only, as the volunteers agreed when they gave consent. So `evaluate.py` can be re-run by anyone.

| File | What is in it |
|---|---|
| `data/landmarks.csv` | one row per camera frame: participant code, hand, experience, round, take, camera shape (width / height), letter, and x, y, z of the 21 hand points as the camera reported them |
| `data/participants.json` | per person and round: device type, camera size, and how the camera shape was found |
| `data/motion.json` | the 23 recorded J and Z movement tries |

| Person | Hand | Sign-language experience | Camera picture | Takes | Frames | How it was recorded |
|---|---|---|---|---|---|---|
| P-OWNER (owner) | right | learning | wide (4:3) | 37 | 6,994 | `record_data.py` |
| P-FE8D | right | none | phone, upright | 24 | 1,263 | volunteer page |
| P-N39D | left | none | wide (4:3) | 24 | 583 | volunteer page |
| P01 | right | none | phone, upright | 24 | 1,094 | volunteer page |
| **Total** | | | | **109** | **9,934** | 24 static letters |

**Takes, not frames, are the real amount of data.** A take is one continuous hold of one letter (about 4 seconds). The camera records about 30 frames a second, so the frames of one take are near-copies of each other: **5,703 of 9,934 frames** are within 0.01 of the frame before. The volunteers recorded each letter once; the owner recorded 9 letters two or three times. So the dataset is closer to 109 examples than to 9,934.

**Camera shape.** MediaPipe gives x as a share of the picture's width and y as a share of its height. In a tall picture from a phone held upright, the same hand gets a much smaller x, so it looks squashed. The app and the training now multiply x by width / height, so the hand keeps its real shape. Two volunteers recorded on upright phones, but their files saved the camera size as "0x0" (a bug, now fixed: the size is saved with every letter). Their camera shape was worked out from the hands themselves: bones do not change length, so the right shape is the one that keeps the 3D bone lengths most constant across frames. This method gives 1.57 and 1.56 for the two recordings with a known 640 × 480 camera (true value 1.33) and 0.84 and 0.89 for the phones, so the phones were clearly upright (3:4).

## Evaluation

Reproduce with `.venv\Scripts\python.exe evaluate.py` (uses the open dataset, writes `docs/evaluation.json`, about 25 minutes). Every test trains the same model as the app; what changes is **which samples are held back**. A fair test never has frames of the same take in both training and testing.

**1. New person (the honest headline).** Train on everyone except one person, test on that person, repeat for each person.

| Left-out person | Hand | Camera | Takes | Accuracy | Letters that fail (below 50%) |
|---|---|---|---|---|---|
| P-OWNER | right | wide (4:3) | 37 | 78.2% | G, P, U, X |
| P-FE8D | right | phone, upright | 24 | 88.8% | P, Q |
| P-N39D | left | wide (4:3) | 24 | 99.1% | none |
| P01 | right | phone, upright | 24 | 94.5% | D |
| **Mean** | | | | **90.2%** | 7 in total |

A model trained only on the three volunteers reads almost none of the owner's G, P and U, so the owner makes these shapes differently from the volunteers. Nobody fluent has checked which of them is right (see [Known limitations](#known-limitations)). Most common mix-ups for a new person: U read as V (301×), P read as X (170×), G read as X (101×), P read as R (89×), X read as L (76×). The project page shows every person × letter score, with failures in red.

**2. The camera-shape fix.** Test 1 without and with the correction:

| Left-out person | Camera | Without fix | With fix |
|---|---|---|---|
| P-OWNER | wide (4:3) | 78.6% | **78.2%** |
| P-FE8D | phone, upright | 90.7% | **88.8%** |
| P-N39D | wide (4:3) | 99.3% | **99.1%** |
| P01 | phone, upright | 92.0% | **94.5%** |
| **Mean** | | 90.2% | **90.2%** |

On average the fix changes little (90.2% → 90.2%; failing person–letter pairs 7 → 7). It helped P01; P-FE8D got slightly worse. Its main purpose is live use: a phone held upright now sees the same hand shape as a laptop. An automated test checks that the D, H, L and Y photos are read the same in a wide and in a tall camera picture (before the fix, a reviewer found D read as X in a tall picture).

**3. More people helps.** Each volunteer, tested by a model trained on the owner only and by one trained on everyone else:

| Volunteer | Owner only | Everyone else |
|---|---|---|
| P-FE8D | 83.0% | 88.8% |
| P-N39D | 93.7% | 99.1% |
| P01 | 77.0% | 94.5% |
| **Mean** | 84.5% | **94.2%** |

Every volunteer got better results with more people in the training data.

**4. A new take by a person the model knows: 95.6%.** The owner recorded 9 letters two or three times (22 takes). Each whole take was tested by a model trained on everything else, including the owner's other takes of that letter:

| Letter | Accuracy on each held-out take |
|---|---|
| C | 100.0% · 100.0% · 100.0% |
| F | 100.0% · 100.0% |
| I | 100.0% · 100.0% · 98.7% |
| L | 99.0% · 100.0% |
| O | 100.0% · 94.7% |
| U | 100.0% · 23.5% |
| V | 100.0% · 100.0% · 92.9% |
| W | 100.0% · 94.8% |
| Y | 100.0% · 100.0% · 98.7% |

Only one person and 9 letters, so this is a rough check. It shows that even for a known person, a new take of a letter can go wrong.

**5. Random frames: 99.5% (inflated).** A random 20% of frames. Almost every test frame has a near-copy from the same take in the training data, so this number is far too optimistic. Earlier versions of this README led with a number like this.

**An earlier test that leaked.** The previous version also had a "same people, new moment" test (98.1%): each take was cut into 5 time blocks, testing on one block and training on the others. A reviewer pointed out that the blocks still come from the same continuous hold, so they leak; holding out whole takes gave 88.9–99.9%. It was replaced by test 4.

**J and Z.** `evaluate_motion.py` replays the 23 J and Z tries recorded by volunteers through the same rules as the app (corrected for camera shape). The first rules caught 10 of the first 20 tries (Z only 1 of 10). The Z rule was then changed using those 20 tries, so they are no longer an independent test. The current rules catch **22 of 23** with no J/Z mix-ups and no false Z on still hands.

### Speed

`measure_speed.py` drives the real app with a fake camera that switches to the next letter the moment the app accepts the previous one, like a perfect, instant signer. Each word is timed like a typing test, from its first letter until the app finishes it, and every 5 characters count as one word.

| | Words per minute |
|---|---|
| The app's limit (perfect, instant signer) | **8.7** (34.1 letters per minute) |
| Average phone typing ([Palin et al., 2019](https://www.pokristensson.com/pubs/PalinEtAlMobileHCI2019.pdf), 37,000 people) | 36.2 |

The limit comes from the timing rules (every letter must be held for 0.5 s, every word ends with 1.5 s of hands down, and a double letter needs the hand lowered in between) and from the hand tracker, which runs on the computer's processor and, on the laptop used for this test, checks the hand about 4 times a second. Real signers are slower, because they need time to form each hand shape. The app now measures each user's own speed (Statistics → signing speed). **Conclusion:** even a perfect signer is about 4 times slower with this app than an average person typing on a phone, which is why it is presented as a learning tool.

### Model comparison

`compare_models.py` asks which choices actually matter. It tries 4 kinds of input (x/y as in the app, x/y/z, "geometry" = distances between points, finger-bend angles and finger directions, and x/y + geometry) with 5 models, and switches off the training tricks one at a time. Every row uses the new-person test; the 95% range comes from re-sampling the takes 1,000 times (results in `docs/model_comparison.json`, about 15 minutes).

| Setup | New-person accuracy | Difference to the app (95% range) | Person–letter pairs that fail |
|---|---|---|---|
| **The app: small neural network, x/y** | **87.7%** | – | 11 |
| Small neural network, geometry | 90.6% | +2.9 (−0.5 to +6.9) | 4 |
| Support vector machine, x/y + geometry | 89.5% | +1.8 (−0.8 to +4.8) | 8 |
| Support vector machine, x/y | 88.0% | +0.3 (−2.4 to +3.2) | 10 |
| Small neural network, x/y/z | 84.0% | −3.8 (−8.1 to +0.5) | 12 |
| Logistic regression, x/y | 82.8% | **−5.0** (−9.9 to −0.2) | 14 |
| Random forest, x/y | 81.8% | **−5.9** (−11.3 to −1.1) | 17 |
| App without rotated/stretched copies | 84.6% | −3.2 (−7.6 to +1.0) | 12 |
| App without mirrored copies | 80.6% | **−7.1** (−13.3 to −1.3); left-handed volunteer 96% → 84% | 17 |
| Worst: k-nearest neighbours, x/y/z | 67.7% | **−20.0** (−26.9 to −13.5) | 28 |

Bold = the whole range is below zero, so clearly worse. All 23 setups are in the file. (The app's 87.7% here is lower than the 90.2% above because, to keep 20 setups fast, every model is trained on every 3rd frame.)

**What this shows:** mirrored copies are essential, depth (z) hurts because the recordings came from two MediaPipe versions that measure it differently, and geometry features look better for all 4 people and cut total failures from 11 to 4. But with 4 people the range still includes "no difference", so the app keeps its simpler input until more people have recorded.

### Why letters fail

`analyze_failures.py` compares the average hand of each failing person with everyone else's (left hands mirrored, each person counted once) and writes `docs/failure_analysis.json` and the picture below.

<p align="center"><img src="docs/analysis/failures.png" width="800" alt="Eight panels comparing the failing person's average hand (red) with everyone else's (blue) for each failing letter"></p>

**5 of the 7 failures are G, P, Q and X,** letters defined by which way the hand points or how a finger bends. The owner's G points up where the others' points sideways; one volunteer's P points sideways where the others' points up; P01's D has the fingers spread much wider. The model is not confused at random: **the people made different hand shapes** for the same letter, and nobody who recorded is fluent in ASL. That makes the fluent-signer check ([TESTING.md](TESTING.md), step 0) the most useful next step. The full story is in the [technical write-up](REPORT.md).

## Known limitations

- **Little data:** 4 people and about 109 separate takes. Each volunteer held each letter once, on one day.
- **Some letters fail completely for some people** (P-OWNER: G, P, U, X; P-FE8D: P, Q; P01: D), even though the average is about 9 in 10.
- **Nobody fluent has checked the letters.** No volunteer knows sign language; they copied the app's pictures. In December 2026 a reviewer found picture problems, now fixed: the G picture hid the thumb, D, I, J, K and U showed the other hand from A, F, L and Y, and the tip "face your palm to the camera" was wrong for G, H, P and Q. The app also reads the guide's own D photo as L. Other mistakes may remain until a fluent signer checks all 26 letters ([TESTING.md](TESTING.md), step 0).
- **Not tested with Deaf or hard-of-hearing users yet,** nor with a real screen-reader session. The plan for this is in [TESTING.md](TESTING.md).
- **J and Z** use hand-tuned rules, checked on only 23 recorded tries that were also used to tune them.
- **Fingerspelling only, ASL only,** and slower than typing (see [What it is – and what it is not](#what-it-is--and-what-it-is-not)).
- Lighting, busy backgrounds and hands at the frame edge reduce reliability.
- The desktop app is Windows-only (speech uses `winsound`).

## Privacy

- The video never leaves the device, and nothing is uploaded.
- The pages load **nothing from other servers**: the MediaPipe library, its WebAssembly files, the hand model and the fonts are served from this site (`docs/vendor/`, `docs/models/`). An automated test fails if a page contacts any other server.
- **Exceptions you should know about:** speech output uses the browser's voices, and some of them (Google voices in Chrome, "Online (Natural)" voices in Edge) work online, so the spoken text goes to Google or Microsoft. "Listen to reply" uses the browser's speech recognition; in Chrome and Edge the audio is sent to Google or Microsoft to be turned into text. The app says this next to the button.
- Volunteer recordings contain only hand-point coordinates and an anonymous code, and volunteers send the file themselves.

## Design decisions

The questions a reviewer is most likely to ask, and the reasons.

- **Why hand points instead of images?** MediaPipe already finds 21 points per hand very reliably. Learning from 42 numbers instead of pixels needs far less data, ignores skin tone, lighting and background by design, runs fast on old phones, and keeps the camera image on the device.
- **Why only x and y (42 features), not z?** The browser and Python versions of MediaPipe measure depth differently, so z values recorded in Python do not match what the browser sees. x and y are consistent in both.
- **Why normalise to the wrist and the largest distance?** So the same hand shape gives the same numbers anywhere in the picture and at any distance from the camera.
- **Why mirrored copies and augmentation?** Mirroring lets one model read left and right hands. Small rotations and stretches stand in for different hand sizes and camera angles, which matters because there are only a few signers.
- **Why a small MLP (and not a Random Forest or a CNN)?** It is accurate on this input, and its weights are just numbers, so the browser runs it in a few lines of JavaScript, with no ML library to download. The desktop app used to have a separate Random Forest; now both apps share the MLP, so there is only one model to train and test. The [model comparison](#model-comparison) backs this up: on x/y, Random Forest and logistic regression do clearly worse on new people, and a support vector machine is no better.
- **Why rules for J and Z?** They are movements, so one frame is not enough. A sequence model needs many recorded movements; there are only 23 tries, so simple, explainable rules checked on those tries are more honest. A learned model is planned once there is more data.
- **Why multiply x by the picture's width / height?** MediaPipe measures x as a share of the width and y as a share of the height, so without it the same hand has a different shape on a laptop (wide picture) and on a phone held upright (tall picture). The model would then need to learn every hand twice, and a hand from a new camera shape would look squashed.
- **Why count takes and hold out whole takes?** Frames from one 4-second hold are near-copies. Any test that puts frames of the same take in training and testing measures memory, not recognition.
- **Why test on a person the model has never seen?** Neighbouring camera frames are near-copies, so a random split puts almost the same frame in training and testing and scores about 99% even though a new person gets about 90%. Leaving out a whole person is what a new user experiences.
- **Why a 0.5 s hold and 70% confidence?** Without them, letters flicker in while the hand moves between shapes. They make input reliable, but they also limit the speed (see [Speed](#speed)). Both can be changed in Settings.
- **Why no server?** Privacy and cost: the video never leaves the device, and GitHub Pages hosts the app for free.

## Testing

- **Automated:** `python -m pytest` runs Python checks (model file, camera-shape fix, the open dataset, J/Z rules, word list) and browser tests with Playwright: the JavaScript model and J/Z rules must give the same answers as Python, a tall phone picture must be read like a wide one, every language file must be complete, the real app must read H, E, Y from photos and build the word HEY, and the pages must not contact other servers. They run on every push with GitHub Actions (badge at the top). Install with `pip install -r requirements-dev.txt` and `python -m playwright install chromium`.
- **With people:** see [TESTING.md](TESTING.md): first a fluent signer checks all 26 letters, then sessions with Deaf and hard-of-hearing users and ASL learners. What fails will be published here.

## Future development

In this order:

1. **A fluent ASL signer checks all 26 letters,** pictures and tips ([TESTING.md](TESTING.md), step 0).
2. **Record 10 or more people, 3 takes per letter on different days** (the volunteer page now has "Record another round on another day"). Report results per person and per letter.
3. **Test with 5 real users, including Deaf people,** and publish what failed.
4. **The Russian/Uzbek manual alphabet,** so the app is useful where it was made, and so it is not one more ASL demo. The pipeline stays the same; it needs new recordings, checked by a fluent signer.
5. **Learned motion:** a small sequence model for J and Z once there are enough recorded tries.

## Run it yourself

**Web app:** open the [live app](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/), or serve the `docs/` folder with any static server (the camera needs `https://` or `localhost`):

```
cd docs
python -m http.server 8000
```

**Desktop app (Windows):**

```
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

**Retrain and re-measure:** record your own signs with `record_data.py` (hold a sign and hold its letter key), import volunteer files with `import_contributions.py`, then:

```
.venv\Scripts\python.exe export_web_model.py     # train the model -> docs/model.json (both apps)
.venv\Scripts\python.exe evaluate.py             # honest accuracy -> docs/evaluation.json
.venv\Scripts\python.exe evaluate_motion.py      # J and Z on recorded tries -> docs/motion_evaluation.json
.venv\Scripts\python.exe measure_speed.py        # the app's speed limit -> docs/speed.json
.venv\Scripts\python.exe compare_models.py       # 23 model/feature setups -> docs/model_comparison.json
.venv\Scripts\python.exe analyze_failures.py     # why letters fail -> docs/failure_analysis.json, docs/analysis/
```

## Project structure

| File | Purpose |
|---|---|
| `docs/index.html`, `docs/app.css`, `docs/app.js` | The web app: page, styles, and the app (camera, screen, speech) |
| `docs/core.js` | The logic with no screen in it: letter model, J/Z rules, "Did you mean" (tested) |
| `docs/contribute.html` | Volunteer data collection page |
| `docs/project.html` | Project page: architecture, data, results (loads the `.json` results) |
| `docs/model.json` | The letter model, used by both apps (made by `export_web_model.py`) |
| `docs/evaluation.json`, `docs/motion_evaluation.json`, `docs/speed.json` | Results (made by `evaluate.py`, `evaluate_motion.py`, `measure_speed.py`) |
| `docs/i18n.js`, `docs/lang/*.js` | Translation engine and one file per language |
| `docs/words.js` | 8,000 common English words for "Did you mean…?" (made by `make_words.py`, needs `pip install wordfreq`) |
| `docs/vendor/`, `docs/models/` | MediaPipe, fonts and the hand model, served from the site ([details](docs/vendor/README.md)) |
| `signmodel.py` | The letter model in Python: camera-shape fix, features, training, loading the data and `model.json` |
| `data/` | The open dataset: hand points, takes and camera shapes of every recording |
| `motion.py` | The J and Z rules in Python (same as `docs/core.js`) |
| `export_web_model.py` | Trains the model on everyone's samples → `docs/model.json` |
| `evaluate.py`, `evaluate_motion.py`, `measure_speed.py` | Honest accuracy, J/Z detection and speed |
| `compare_models.py`, `analyze_failures.py` | Which features and models matter; why some letters fail (→ `docs/model_comparison.json`, `docs/failure_analysis.json`, `docs/analysis/`) |
| `record_data.py`, `import_contributions.py` | Record your own samples; combine everyone's files into the open dataset in `data/` |
| `data.csv` | The owner's recordings |
| `app.py`, `engine.py`, `ui.py`, `speech.py`, `speaker.py` | Desktop app |
| `fakecam.py`, `record_demo.py`, `make_screenshots.py` | Drive the real app with a fake camera: demo GIF and screenshots |
| `tests/`, `.github/workflows/tests.yml` | Automated tests and the GitHub Actions setup |
| `TESTING.md` | Plan for the fluent-signer check, the next recordings and tests with real users |
| `REPORT.md`, `MODEL_CARD.md`, `DATASHEET.md` | Technical write-up; model card and datasheet in the standard formats |
| `LICENSE` | MIT licence for the code (other licences listed inside) |

## Collecting data from more people

[`docs/contribute.html`](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/contribute.html) lets volunteers record the alphabet in their browser (about 6 minutes):

- Only the 21 hand-point coordinates are saved, never video or photos. Volunteers give consent first (including that the numbers may be published in the open dataset) and get an anonymous code.
- It records the 24 static letters (about 4 seconds each, one take) and 5 tries each of J and Z, and the camera picture's size for every letter.
- At the end the volunteer downloads or shares one .txt file (JSON inside). Nothing is uploaded automatically. **"Record another round on another day"** starts a new round under the same code, so the data shows how a person's signs vary from day to day.
- Put received files in `contributions/` and run `import_contributions.py`. It builds the open dataset in `data/`. The original files stay out of Git, because they also hold dates and screen sizes.
- Organisers can give each volunteer a code with a link like `contribute.html?pid=P03`.

## Feedback

Do you use sign language? Your experience matters more than guesses. Please [open an issue](https://github.com/shaxabdul2004-spec/sign-to-speech-translator/issues/new) with what works, what doesn't, and what you would need.

## Credits

Built as a learning project with the help of an AI coding assistant (Claude). Hand tracking: Google MediaPipe. Fonts: Outfit and Inter (SIL Open Font License). Sign pictures: most are AI-generated; G, M, N, P and T are public-domain drawings from wpclipart.com via Wikimedia Commons. Licence: MIT for the code ([LICENSE](LICENSE)); MediaPipe, the fonts and the drawings keep their own licences.
