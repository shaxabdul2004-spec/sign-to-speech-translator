# SignSpeak AI — Sign-to-Speech Translator

*Your hands. Our AI.* A real-time app that reads American Sign Language (ASL) alphabet letters from a webcam, builds them into words, and speaks them out loud.

## Features

- **All 26 letters** of the ASL alphabet: 24 hand shapes, plus **J** and **Z**, which are recognised from their movement (web version)
- Tracks both hands at once with MediaPipe (21 points per hand); **either hand** can sign
- Sentence builder with undo/redo, delete, space and editing by keyboard
- Words are spoken with the most natural voice available (Edge "Natural" and Google voices first), with adjustable speed
- Live confidence meter, adjustable confidence and hold-time settings, camera picker
- Dark and light theme, works on phones and laptops
- Sign language guide with a picture of every letter
- Clear help messages when something goes wrong: no camera, camera permission denied, camera busy, hand partly outside the picture, poor lighting, uncertain letter, and a one-click **Undo** for wrong letters
- Desktop app (Python/Tkinter) with the same recognition, for offline use

## Try it in your browser

**Live demo:** https://shaxabdul2004-spec.github.io/sign-to-speech-translator/

The web version in `docs/` runs entirely in the browser (Chrome or Edge recommended): MediaPipe finds the hand, a small neural network exported from this project guesses the letter, and the browser's built-in speech reads it aloud. The camera video never leaves the device.

## How it works

1. **OpenCV** reads frames from the webcam.
2. **MediaPipe** finds 21 points on the hand (63 numbers: x, y, z for each).
3. The points are made relative to the wrist and scaled, so hand position and distance matter less.
4. A **scikit-learn** model predicts the letter (a Random Forest on the desktop, a small neural network on the website). It was trained on each recorded hand and its mirror image, so left and right hands both work.
5. **pyttsx3** turns the letter or word into speech.

## Setup (Windows)

Built with Python 3.14.

```
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The hand model file `hand_landmarker.task` must be in the project folder. If it is missing, download it from
https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task

## Run

Run these commands from the project folder.

```
.venv\Scripts\python.exe train_model.py
.venv\Scripts\python.exe app.py
```

`translator.py` is a simpler version in a plain OpenCV window (Tab switches voice there).

| Action | How |
|---|---|
| Add a letter | Hold the sign until the yellow bar fills (about half a second) |
| Two letters at once | Show one with each hand; the left one on screen is added first |
| Double letter | Lower your hand briefly, then show the sign again |
| Finish a word | Keep your hands out of view for about 2 seconds, or press Space |
| Delete a letter | Backspace or the Delete button |
| Change voice | Voice menu |
| Quit | Esc |

## Record your own signs

```
.venv\Scripts\python.exe record_data.py
```

Hold a sign and hold down its letter key (English keyboard layout) to save samples to `data.csv`. Press Esc to quit, then run `train_model.py` again. Record a similar number of samples for each letter.

## Files

| File | Purpose |
|---|---|
| `record_data.py` | Saves hand samples to `data.csv` |
| `features.py` | Normalizes the hand points |
| `train_model.py` | Trains the model and saves `model.pkl` |
| `app.py` | The desktop app (Tkinter) |
| `engine.py` | Hand detection, letter guessing and spelling logic |
| `ui.py` | Drawing on the camera picture |
| `translator.py` | Simple OpenCV-window version |
| `speech.py`, `speaker.py` | Speech output |
| `export_web_model.py` | Trains a small neural network and saves `docs/model.json` for the website |
| `export_guide.py` | Saves a typical example of each letter to `docs/guide.json` |
| `docs/` | The web version (`index.html`, `model.json`, `guide.json`, `logo.svg`, `signs/` pictures), published with GitHub Pages |
| `webcam.py`, `hand_tracker.py` | Early learning steps |

## Results and limitations

- About 99.8% (website) and 99.5% (desktop) accuracy on held-out samples, including their mirror images. All samples come from one person, and the test samples are very similar to the training ones, so accuracy for other people or other lighting is likely lower and has not been measured.
- J and Z are recognised from movement on the website only; the desktop app does not recognise them.
- It spells letters; it does not understand sign-language words or grammar.
- Windows only, because speech playback uses `winsound`.

## Built with

Built with the help of an AI coding assistant (Claude).

Sign pictures: A–I are AI-generated images; the others are public-domain drawings from wpclipart.com via Wikimedia Commons.
