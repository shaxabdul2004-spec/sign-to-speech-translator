# Datasheet: SignSpeak AI fingerspelling hand-point dataset

A short description of the data in [`data/`](data/), following the questions of
*Datasheets for Datasets* (Gebru et al., 2021). Numbers are as of December 2026; `evaluate.py`
recomputes them.

## Why it was made

To train and honestly test a model that reads the 24 static letters of the American Sign Language
(ASL) manual alphabet from hand landmarks, for SignSpeak AI, a student learning project. J and Z are
movements and are stored separately, to check the app's movement rules.

## What is in it

| | |
|---|---|
| People | 4: the project owner and 3 volunteers, under anonymous codes |
| Hands | 3 right-handed, 1 left-handed |
| Sign-language experience | owner: learning; volunteers: none. **Nobody is fluent.** |
| Static letters | 24 (A–Y without J), each person recorded all of them |
| Frames | 9,934 (one row each in `data/landmarks.csv`) |
| Takes | 109. A take is one continuous hold of one letter (about 4 seconds). Volunteers have 1 take per letter; the owner has 2–3 takes for 9 letters. **Takes, not frames, are the independent examples.** |
| Movement tries | 23 J and Z tries from the volunteers (`data/motion.json`) |
| Devices | owner and P-N39D: computer, 640 × 480 camera. P01 and P-FE8D: phone held upright. |

Each frame holds the x, y, z of the 21 hand points that Google MediaPipe finds, never an image. x and y
are shares of the picture's width and height, mirrored like a selfie view; z is MediaPipe's relative
depth. Each row also has the participant code, hand, experience, round, take number and the camera
picture's width / height ("aspect"), which is needed to get the true hand shape (see `signmodel.true_shape`).

**Not in it:** video, photos, names, ages, dates, screen sizes or anything else about the people. The
volunteers' original files, which also contain dates and screen sizes, are kept private.

## How it was collected

- **Owner:** `record_data.py` (Python, MediaPipe 1.2.3, detector confidence 0.3) while holding a letter
  key, November–December 2026. Some letters were re-recorded later, which is why they have 2–3 takes.
- **Volunteers:** the [volunteer page](https://shaxabdul2004-spec.github.io/sign-to-speech-translator/contribute.html)
  in their own browser (MediaPipe Tasks Vision 0.10.14, detector confidence 0.6), December 2026. They
  watched a short walkthrough, gave consent, then held each letter for about 4 seconds while copying the
  app's sign pictures and tips. Frames were only kept when exactly one whole hand was in the picture.
- **Labels** come from the letter being recorded, not from a later check. Nobody fluent in ASL has
  checked them. The volunteers copied the app's pictures, and a reviewer later found problems in them
  (the G picture hid the thumb; some pictures showed the other hand; the tip "face your palm to the
  camera" was wrong for G, H, P and Q). **The recorded G, H, P and Q shapes may therefore be partly wrong.**
- **Camera shape:** the two phone volunteers' files saved the camera size as "0x0" (a bug, now fixed). Their
  aspect was estimated from the hands themselves: the width / height that keeps the 3D bone lengths most
  constant. On the two recordings with a known 640 × 480 camera the method gives 1.56–1.57 (true: 1.33);
  for the phones it gives 0.84 and 0.89, so they were recorded upright and are stored as 3:4 (0.75).
  Details in `data/participants.json`.
- One more volunteer (P02) sent an empty file; it is not included.

## Consent

Volunteers agreed, before recording, that "the hand-point numbers may be published in the project's
open dataset on GitHub, together with your anonymous code", and confirmed they were 16 or older or had a
parent's or guardian's agreement. They could stop at any time and choose what to send.

## Known problems and how to use it

- **Very small:** 4 people and about 110 takes. Results on it say little about the general population.
- **Near-copies:** about 30 frames a second, so frames of one take are almost identical. Never put frames
  of the same take into both training and testing; split by person or by take (`evaluate.py` shows how).
- **Different pipelines:** the owner's z values come from Python MediaPipe and the volunteers' from the
  browser, which measure depth differently. The app's model uses only x and y.
- **No fluent signers and possibly wrong labels** (see above). Do not use it as a reference for correct ASL.
- **Mirrored coordinates and left hands:** a left hand looks like a mirrored right hand; the app's model
  learns mirrored copies of everything.

Good uses: learning about honest evaluation with small, correlated data; testing hand-landmark features.
Not suitable for: claiming how well ASL recognition works in general, or for any decision about a person.

## Distribution and maintenance

Published in this repository under the terms in [LICENSE](LICENSE). New volunteers are added by
`import_contributions.py`, which rebuilds `data/` from the original files. The owner maintains it;
please report problems by [opening an issue](https://github.com/shaxabdul2004-spec/sign-to-speech-translator/issues/new).
