<p align="center"><img src="docs/logo.svg" width="96" alt="SignSpeak AI logo"></p>

<h1 align="center">SignSpeak AI</h1>
<p align="center"><b>Your hands. Our AI.</b><br>Real-time ASL fingerspelling to speech, in the browser.</p>

<p align="center">
  <a href="https://shaxabdul2004-spec.github.io/sign-to-speech-translator/"><b>Open the app</b></a> ·
  <a href="https://shaxabdul2004-spec.github.io/sign-to-speech-translator/project.html"><b>Project page</b></a> ·
  <a href="#evaluation">Results</a> ·
  <a href="#known-limitations">Limitations</a>
</p>

<p align="center"><img src="docs/demo.gif" width="800" alt="Demo: the app tracks a hand, recognises H, E and Y, and completes the word HEY"></p>
<p align="center"><sub>Real recording of the live app spelling <b>HEY</b>. The camera is fed the sign-guide photos automatically (<code>record_demo.py</code>), so the demo can be re-made after every change.</sub></p>

## Overview

SignSpeak AI reads the American Sign Language (ASL) fingerspelling alphabet from a webcam, builds the letters into words and sentences, and speaks them aloud. It runs entirely on the user's device: no video is uploaded, and there is no server.

There are two versions that share the same data and approach:

- **Web app** (`docs/`): a single HTML page hosted on GitHub Pages. Nothing to install.
- **Desktop app** (`app.py`): Python and Tkinter, for offline use on Windows.

**Status:** a learning and portfolio project. It works well for the person whose hands it was trained on. It has not been validated with other signers or with Deaf users (see [Known limitations](#known-limitations)).

### Features

- All **26 letters**: 24 static hand shapes, plus **J** and **Z** recognised from movement (web app)
- One or two hands at once, left or right hand
- Live confidence meter with a low-confidence warning, adjustable threshold and hold time
- Sentence builder: animated letters, highlighted newest letter, undo/redo, editing, replay of the last sentence; Delete works even after a word was spoken, and the voice can be stopped
- **Practice mode:** sign the letter shown and get instant feedback ("That looks like N, not M" plus a tip). Rounds have no repeats, letters marked "I find this hard" come up 3× as often, and mastered letters are skipped
- **"Did you mean…?":** after each word, if it is not one of 8,000 common English words, the app offers the closest real words to tap (HELLP → HELP, YOV → YOU). Letters the AI often mixes up (U/V, P/X, G/X…, taken from the evaluation) count as near misses, and a missing double letter (HELO → HELLO) is cheap, because signing the same letter twice is hard. Names and real words are left alone
- **Two-way conversation:** "Listen to reply" turns the other person's speech into large text, so a deaf user can read the answer. It uses the browser's speech recognition (Chrome, Edge, Safari) in the page language, and replies are saved in History
- **History:** finished and spoken sentences are saved in the browser, with replay, copy and delete
- **Statistics:** letters recognised, average confidence, average recognition time, letters you corrected, practice accuracy and "letters to work on"; stored only on the device
- Finished words are spoken; the whole sentence is read when the hands are lowered for 4 seconds
- Natural voices first (Edge "Natural", Google), adjustable speed
- Clear recovery messages for: camera missing, busy or disconnected; permission denied; hand outside the picture; poor lighting
- Picture guide for every letter, dark and light theme
- **12 languages:** English, 中文, हिन्दी, Español, العربية, Français, বাংলা, Português, Русский, Bahasa Indonesia, اردو and O'zbekcha – the world's most spoken languages, plus Uzbek. Chosen automatically from the device language and switchable at any time; Arabic and Urdu use a right-to-left layout. Each language is a small separate file (`docs/lang/`), downloaded only when chosen, so slow phones stay fast
- **Fast start on slow or older phones:** the camera turns on at once while the AI downloads in the background with a progress percentage, and on slow devices the AI checks fewer frames so the picture stays smooth
- Phones and tablets: the current letter and sentence are shown on the camera picture, with large touch buttons underneath
- Accessibility: keyboard navigation, screen-reader announcements, high-contrast support, passes automated axe-core checks

## Screenshots

| Light theme | Low-confidence warning |
|---|---|
| ![Light theme](docs/screenshots/app-light.png) | ![Low confidence](docs/screenshots/low-confidence.png) |
| **Camera problem help** | **Guide and settings** |
| ![Permission denied](docs/screenshots/permission-denied.png) | ![Guide and settings](docs/screenshots/guide-settings.png) |

<p align="center"><img src="docs/screenshots/phone.png" width="520" alt="The app on phone screens"></p>

The camera input in these screenshots is a photo of a hand fed in as a test camera, so the landmarks, letters and confidence values are real model output.

## How it works

```mermaid
flowchart LR
    A[Webcam frame] --> B[MediaPipe Hand Landmarker<br/>21 points per hand]
    B --> C[Normalise<br/>wrist = origin, scale to 1]
    C --> D[Classifier<br/>24 static letters]
    B --> E[Motion trail<br/>J and Z rules]
    D --> F[Decision logic<br/>confidence + hold time]
    E --> F
    F --> G[Sentence builder]
    G --> H[Text-to-speech]
```

1. **Camera:** frames come from `getUserMedia` (web) or OpenCV (desktop).
2. **Landmarks:** MediaPipe finds 21 points (x, y, z) on each hand. The image itself is never used after this step.
3. **Features:** the points are made relative to the wrist and divided by the largest coordinate, so the hand's position in the frame and its distance from the camera don't matter.
4. **Classifier:** a small model picks one of 24 static letters. J and Z are drawn in the air, so they are detected from the movement of a fingertip (last 1.8 seconds for J, 3 seconds for Z).
5. **Decision logic:** a letter is added only if its probability is above the threshold (default 70%) and it stays the same for the hold time (default 0.5 s). Hands down for 1.5 s finishes a word; 4 s finishes the sentence.
6. **Speech:** the Web Speech API (web) or pyttsx3 (desktop).

### Technology stack

| Layer | Web app | Desktop app |
|---|---|---|
| Language | HTML, CSS, JavaScript (one file, no build step) | Python 3.14 |
| Camera | `getUserMedia` | OpenCV |
| Hand tracking | MediaPipe Tasks Vision 0.10.14 (WebAssembly) | MediaPipe 1.2.3 (Tasks API) |
| Classifier | MLP trained in scikit-learn, exported to JSON, run in plain JS | scikit-learn Random Forest |
| Speech | Web Speech API | pyttsx3 in a separate process, played with winsound |
| UI | Responsive, dark/light theme | Tkinter + Pillow |
| Hosting | GitHub Pages | Local |

## Model architecture

Both models learn every recorded sample **and its mirror image**, so the left hand works without a separate model.

**Web model: multilayer perceptron** (`export_web_model.py` → `docs/model.json`)

| | |
|---|---|
| Input | 42 values: x and y of 21 landmarks. Depth (z) is left out because the browser's MediaPipe measures it differently. |
| Layers | 42 → 96 (ReLU) → 24 (softmax), 6,456 parameters, about 66 KB of JSON |
| Training | scikit-learn `MLPClassifier`, Adam optimiser, up to 1,500 iterations |
| Augmentation | each sample + 3 copies rotated ±20°, stretched 0.85–1.15× and jittered (σ = 0.004); then all mirrored |
| Inference | matrix multiply + ReLU + softmax in about 15 lines of JavaScript |

**Desktop model: Random Forest** (`train_model.py` → `model.pkl`): 63 inputs (x, y, z), 100 trees, `class_weight="balanced"`.

**J and Z: motion rules.** J: only the little finger is straight and its tip follows a curve. Z: the index finger points and its tip makes at least two sideways strokes while moving down (3-second window, so slow phones still catch it).

**False-letter protection:** detector confidence ≥ 0.6; hands smaller than 5% of the frame are ignored; a new hand must be visible for 0.3 s; hands touching the frame edge are not read.

## Dataset

Recorded for this project with `record_data.py`: hold a sign, hold its letter key, and every frame with a detected hand is saved as one row in `data.csv`. Each row is the label followed by 63 numbers (x, y, z of 21 landmarks, normalised to the image size).

| | |
|---|---|
| Samples | **6,994** |
| Letters | 24 static letters (A–Y without J) |
| Samples per letter | 250–407 |
| Signers | **1** (one webcam, indoor light) |

## Evaluation

Reproduce with `.venv\Scripts\python.exe evaluate.py` (writes `docs/evaluation.json`).

| Model | Test accuracy | Mirrored (left hand) | 5-fold cross-validation |
|---|---|---|---|
| Web (MLP, x/y) | **99.2%** | 99.1% | 99.6% ± 0.1% |
| Desktop (Random Forest, x/y/z) | **99.4%** | 99.4% | 99.1% ± 0.1% |

The test set is a stratified 20% held out from training (1,399 samples). "Mirrored" is the same test set flipped left-to-right. Most common mix-ups (web model): O read as D (4x), U read as B (4x), U read as R (2x), K read as R (2x).

> **These numbers are an upper bound.** All samples come from one person in one setting, and the test samples come from the same recording sessions as the training samples.

**A first check on a different hand:** photos of another person's hand (letters A–I) are run through the same hand tracker and model. The first version read only **4 of 9** correctly. After A, B, T, M, N and D were re-recorded, it reads **6 of 9** (A, B, C, D, F, H); G is still read as X, and no hand is detected in E and I. Nine photos is a small, informal test, but it shows clearly that the model needs data from more signers.

### Evaluation with more people (in progress)

- **Participant-independent test:** once volunteer data is imported (`import_contributions.py`), `evaluate.py` also trains on everyone except one person and tests on that person, for each person. This "new user" accuracy is the honest headline number, and the project page shows it automatically.
- **J and Z:** `evaluate_motion.py` measures how many recorded J and Z tries the movement rules catch, checks for J/Z mix-ups, and searches for better rule settings. `--selftest` runs it on synthetic movements.
- **Status:** 4 people so far (9,934 hand samples, one left-handed). J/Z rules on 23 recorded tries: the old rules caught 10 of 20; the new rules catch **21 of 23 (91%)** with no J/Z mix-ups and no false Z on still hands. One volunteer's 3 tries were not used for tuning and were all caught. Participant-independent letter results (train on 3 people, test on the 4th): **mean 89.9%**, best 98.6% (the left-handed volunteer), worst 78.7% (the owner, whose G, P and U differ from the volunteers'). Most common mix-ups for new people: U→V, Q→X, P→X/R, G→X. This is the honest number for a new user; the 99% figures above are for people the model has already seen. **More people helps:** tested on each volunteer, a model trained on the owner only scored 85.8% on average (83.4 / 93.1 / 80.9%); adding the other volunteers raised it to 93.7% (90.9 / 98.6 / 91.6%). The published models (`docs/model.json`, `model.pkl`) are now trained on all 9,934 samples from 4 people; `train_model.py` and `export_web_model.py` use `dataset_all.csv` when it exists, else `data.csv`.

## Known limitations

- **Few signers:** only 4 people so far; a new person gets about 90% of letters right (see Evaluation).
- **Similar shapes:** the few test mistakes are O/D, U/B, U/R and K/R (web model) and O/D, U/V (desktop). On another person's hand, G is read as X.
- **J and Z** use hand-tuned rules, validated on only 23 tries from 4 people; the desktop app does not recognise them.
- **Fingerspelling only:** Deaf signers mostly use whole-word signs, facial expressions and grammar. This app does not understand ASL sentences.
- **Not tested with Deaf or hard-of-hearing users** yet, nor with a real screen-reader session.
- Lighting, busy backgrounds and hands at the frame edge reduce reliability.
- Speech quality depends on the browser's voices. The desktop app is Windows-only (speech uses `winsound`).

## Future development

1. **More signers:** collect recordings from many people (with consent) and report accuracy on people the model has never seen.
2. **Test with the Deaf community:** usability sessions, and screen-reader testing with real users.
3. **Learned motion:** replace the J/Z rules with a small sequence model trained on recorded movements.
4. **Word suggestions:** autocomplete and spelling correction.
5. **Common whole-word signs:** hello, thank you, yes, no.
6. **Practice mode:** the app shows a letter, the user signs it, and gets feedback.

## Run it yourself

**Web app:** open the [live demo](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/), or serve the `docs/` folder with any static server (the camera needs `https://` or `localhost`):

```
cd docs
python -m http.server 8000
```

**Desktop app (Windows):**

```
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe train_model.py
.venv\Scripts\python.exe app.py
```

`hand_landmarker.task` must be in the project folder. If it is missing, download it from
https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task

**Record your own signs:** run `record_data.py`, hold a sign and hold its letter key (English keyboard layout). Then retrain with `train_model.py` (desktop) and `export_web_model.py` (web).

## Project structure

| File | Purpose |
|---|---|
| `docs/index.html` | The web app (UI, hand tracking, classifier, J/Z rules, speech) |
| `docs/project.html` | Project page: architecture, data, results |
| `docs/model.json` | Web model weights (made by `export_web_model.py`) |
| `docs/evaluation.json` | Evaluation results (made by `evaluate.py`) |
| `docs/signs/`, `docs/screenshots/` | Guide pictures and screenshots |
| `record_data.py` | Records labelled hand samples into `data.csv` |
| `data.csv` | The dataset |
| `features.py` | Landmark normalisation |
| `train_model.py` | Trains the desktop Random Forest → `model.pkl` |
| `export_web_model.py` | Trains the web MLP → `docs/model.json` |
| `export_guide.py` | Saves a typical example of each letter → `docs/guide.json` |
| `evaluate.py` | Measures both models, plus the participant-independent test when volunteer data exists → `docs/evaluation.json` |
| `evaluate_motion.py` | Measures J and Z detection on recorded tries and suggests better rule settings |
| `import_contributions.py` | Combines volunteer files into `dataset_all.csv` and `motion_all.json` |
| `docs/contribute.html` | Volunteer data collection page |
| `docs/i18n.js` | Translation engine and the numbered English texts |
| `docs/lang/*.js` | One file of translations per language (add a file to add a language) |
| `docs/words.js` | 8,000 common English words for "Did you mean…?" (made by `make_words.py`, which needs `pip install wordfreq`) |
| `record_demo.py` | Re-records the README demo GIF automatically (fake camera + screenshots) |
| `app.py`, `engine.py`, `ui.py` | Desktop app: window, recognition logic, drawing |
| `speech.py`, `speaker.py` | Desktop speech in a separate process |
| `translator.py` | Simpler desktop version in an OpenCV window |
| `webcam.py`, `hand_tracker.py` | Early learning steps |

## Collecting data from more people

The biggest limitation was that all training data came from one person; it now comes from 4, and more are welcome. [`docs/contribute.html`](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/contribute.html) lets volunteers record the alphabet in their browser (about 6 minutes):

- Only the 21 hand-point coordinates are saved, never video or photos. Volunteers give consent first and get an anonymous code.
- It records the 24 static letters (about 4 seconds each) and 5 tries each of J and Z, and notes whether the app's movement rules detected them.
- At the end the volunteer downloads or shares one .txt file (JSON inside). Nothing is uploaded automatically.
- Put received files in `contributions/` and run `import_contributions.py`. It builds `dataset_all.csv` (one row per sample, with a participant code) and `motion_all.json`, and prints a summary per person. These files stay out of Git by default (`.gitignore`).
- Organisers can give each volunteer a code with a link like `contribute.html?pid=P03`.

## Feedback

Do you use sign language? Your experience matters more than guesses. Please [open an issue](https://github.com/shaxabdul2004-spec/sign-to-speech-translator/issues/new) with what works, what doesn't, and what you would need.

## Credits

Built as a learning project with the help of an AI coding assistant (Claude). Hand tracking: Google MediaPipe. Sign pictures: most are AI-generated; M, N, P and T are public-domain drawings from wpclipart.com via Wikimedia Commons.
