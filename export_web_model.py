"""Train the letter model on every recorded sample and save it as docs/model.json.

Run:  .venv\\Scripts\\python.exe export_web_model.py

Both apps use this one file: the website runs it in JavaScript (docs/core.js), the desktop app with
numpy (signmodel.py). How the model is built is explained in signmodel.py:
- only x and y are used (the browser's MediaPipe measures depth differently)
- every sample is also learned slightly turned and stretched ("augmentation"), so a tilted or
  differently shaped hand is still recognised
- every sample is also learned mirrored, so the left hand works too
- x is multiplied by the camera picture's width / height, so tall phone pictures give the same shape

Training data: data/landmarks.csv (you + volunteers, made by import_contributions.py) if it exists,
else data.csv (your recordings only). For honest accuracy numbers, run evaluate.py: it tests on
people the model has never seen.
"""
import json

import numpy as np

import signmodel

people = signmodel.load_people()
hands = [h for p in people.values() for h in p["hands"]]
labels = np.array([L for p in people.values() for L in p["labels"]])
print(f"Training on {len(hands)} samples from {len(people)} people, {len(set(labels))} letters...")
model = signmodel.fit(hands, labels)
with open("docs/model.json", "w") as file:
    json.dump(signmodel.to_json(model), file)
print("Saved docs/model.json. Run evaluate.py for honest accuracy numbers.")
