# Model card: SignSpeak AI letter model

Following the questions of *Model Cards for Model Reporting* (Mitchell et al., 2019). Numbers come from
`docs/evaluation.json`, `docs/model_comparison.json` and `docs/failure_analysis.json` (December 2026).

## What it is

- **Task:** read one of the 24 static letters of the ASL manual alphabet (A–Y without J) from one hand.
  J and Z are movements and are handled by separate hand-written rules (`motion.py`, `docs/core.js`).
- **Input:** the 21 hand points from Google MediaPipe, x and y only. x is multiplied by the camera
  picture's width / height, then everything is moved so the wrist is at 0 and scaled so the largest
  coordinate is 1 (42 numbers).
- **Model:** a small neural network, 42 → 96 (ReLU) → 24 (softmax), 6,456 parameters, scikit-learn
  `MLPClassifier` (Adam, up to 1,500 iterations). Stored as plain numbers in `docs/model.json` and run
  by both apps: JavaScript in the browser (`docs/core.js`), numpy on the desktop (`signmodel.py`).
- **Training data:** all 9,934 frames (109 takes) of the 4 people in [`data/`](data/)
  ([datasheet](DATASHEET.md)), each plus 3 slightly turned and stretched copies, and all of them mirrored.
- **Use in the app:** a letter is accepted only if the model is at least 70% sure and the answer stays
  the same for 0.5 s.

## Intended use

Practising and learning ASL fingerspelling, and spelling short words and names, as a learning tool.
**Not** for translating sign language, not for communication where mistakes matter, and not for any
decision about a person. It knows only the ASL manual alphabet.

## How well it works

All tests train the same model on some people or takes and test on others (`evaluate.py`).

| Test | Result |
|---|---|
| A person the model has never seen (mean of 4 people) | **90.2%** of frames; worst person 78.2% |
| Letters that fail completely for a new person (below 50%) | **7** person–letter pairs: owner G, P, U, X; P-FE8D P, Q; P01 D |
| A new take of a letter, person known (owner, 22 takes) | 95.6% mean; worst take 23.5% (owner's second U) |
| Random frames (shown only to warn: near-copies of test frames are in training) | 99.5% |

**Who it works worse for:** people whose hand shapes differ from the other recorded people. The model
works best for P-N39D (99.1%) and worst for the owner (78.2%), whose G, P and X point in a different
direction from the volunteers'. Because the four people do not agree on how to make G, P, Q and X (see
the failure analysis below), this is at least partly a **labelling** problem, not only a model problem.

**Most common mix-ups:** U read as V, P read as X, G read as X, P read as R, X read as L.

## What was tried (`compare_models.py`)

Every option tested with the "new person" test (trained on every 3rd frame for speed, so the app's model
scores 87.7% here instead of 90.2%). The 95% intervals come from re-drawing each test person's takes
1,000 times; "vs. app" compares on the same draws.

| Option | Accuracy | vs. app's model | Letters failing |
|---|---|---|---|
| **App's model with "geometry" features** (finger distances, bend angles, hand direction) | **90.6%** | +2.9% (−0.5 to +6.9) | **4** |
| App's model, xy (what the app uses) | 87.7% | – | 11 |
| Support vector machine, xy | 88.0% | +0.3% | 10 |
| Logistic regression, xy | 82.8% | −5.0% (significant) | 14 |
| Random forest, xy | 81.8% | −5.9% (significant) | 17 |
| App's model with depth (xyz) | 84.0% | −3.8% | 12 |
| App's model without turned/stretched copies | 84.6% | −3.2% | 12 |
| App's model without mirrored copies | 80.6% | −7.1% (significant) | 17 |
| App's model without both | 75.5% | −12.2% (significant) | 20 |

What this shows:

- **Mirrored copies matter most.** Without them, the left-handed volunteer drops from 96.2% to 84.2%.
- **Depth (z) hurts** every model, because the owner's data comes from Python MediaPipe and the
  volunteers' from the browser, which measure depth differently.
- **Geometry features look better** (better for all 4 people, and 4 instead of 11 failing letters), but
  the interval still includes no difference, so it is not proven. The app keeps xy until more signers
  can confirm it. These intervals only cover which takes were recorded, not which people; with 4 people
  the true uncertainty for a new person is larger.

## Why letters fail (`analyze_failures.py`)

The average hand of each failing person is compared with everyone else's (each person counted once).
Picture: [`docs/analysis/failures.png`](docs/analysis/failures.png).

| Failing pair | Read as | Biggest difference from the others |
|---|---|---|
| Owner G | X 40%, L 15% | the index finger points up (33°) instead of sideways (−95°) |
| Owner X | X 34%, L 30% | the index finger is barely bent (21° vs 58°) and points up |
| Owner P | X 46%, R 36% | the thumb tip is in a very different place (1.3 hand-lengths away). Nobody's P points clearly down, as the tip asks |
| Owner U | V 74% | small difference in thumb position only |
| P-FE8D P | X 100% | the index finger points sideways (−94°) where the others point up (16°); fingers less spread |
| P-FE8D Q | G 44% | the hand and index finger point in a different direction |
| P01 D | R 96% | index and middle finger spread far apart (133° vs 74°) |

Five of the seven failures are G, P, Q and X: letters defined by **which way the hand points** or **how
much a finger bends**. G, P and Q are the letters whose picture or tip a reviewer found wrong, and nobody who
recorded is fluent. The most useful next step is therefore not a new model but a fluent signer
checking these letters, then recording more people ([TESTING.md](TESTING.md)). The owner's failed U take
has no clear cause in these measures.

## Limitations and risks

- Only 4 people (109 takes), nobody fluent, possibly wrong labels for G, H, P and Q.
- Not tested with Deaf or hard-of-hearing users.
- Single frames only: the model does not use movement (J and Z use rules tuned on 23 tries).
- Lighting, busy backgrounds and hands at the picture's edge make MediaPipe less reliable.
- A wrong letter can be spoken aloud; the app shows the letters and lets the user correct them.

## Reproduce

```
.venv\Scripts\python.exe export_web_model.py   # train -> docs/model.json
.venv\Scripts\python.exe evaluate.py           # tests -> docs/evaluation.json (about 25 min)
.venv\Scripts\python.exe compare_models.py     # options -> docs/model_comparison.json (about 15 min)
.venv\Scripts\python.exe analyze_failures.py   # failures -> docs/failure_analysis.json, docs/analysis/failures.png
```
