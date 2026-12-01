# Sign-to-Speech Translator

A real-time program that reads sign-language letters from a webcam, builds them into words, and speaks them out loud.

## Features

- Tracks one hand live with MediaPipe (21 points)
- Recognizes 12 static letters of the American Sign Language alphabet: **A B C D F I L O U V W Y**
- Spelling mode: signed letters join into a word, which is then spoken
- Speech runs in a separate process, so the video does not freeze

## How it works

1. **OpenCV** reads frames from the webcam.
2. **MediaPipe** finds 21 points on the hand (63 numbers: x, y, z for each).
3. The points are made relative to the wrist and scaled, so hand position and distance matter less.
4. A **scikit-learn** Random Forest predicts the letter.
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
.venv\Scripts\python.exe translator.py
```

| Action | How |
|---|---|
| Add a letter | Hold the sign for about half a second |
| Double letter | Lower your hand briefly, then show the sign again |
| Finish a word | Keep your hand out of view for about 2 seconds |
| Delete a letter | Backspace |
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
| `translator.py` | Live translator with spelling mode |
| `speech.py`, `speaker.py` | Speech output |
| `webcam.py`, `hand_tracker.py` | Early learning steps |

## Results and limitations

- About 99% accuracy on held-out samples. All samples come from one person, and the test samples are very similar to the training ones, so accuracy for other people or other lighting is likely lower and has not been measured.
- Letters that involve movement (J, Z) cannot be recognized, because each frame is classified on its own.
- It spells letters; it does not understand sign-language words or grammar.
- Windows only, because speech playback uses `winsound`.

## Built with

Built with the help of an AI coding assistant (Claude).
