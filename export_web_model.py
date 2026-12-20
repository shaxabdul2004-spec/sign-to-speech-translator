"""Train a small neural network and save it as docs/model.json for the website.

The website cannot run scikit-learn, so we save the network's numbers (weights)
and the page does the same maths in JavaScript.

Differences from train_model.py, to make the website more reliable:
- Only x and y are used. The browser's MediaPipe measures depth (z) differently.
- Each sample is also learned slightly rotated and stretched ("augmentation"),
  so a tilted or differently shaped hand is still recognised.
- Each sample is also learned mirrored, so the left hand works too. (The page used to
  try every hand both ways round, but a mirrored F looked like a W.)
"""
import csv
import os
import json
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier


def normalize_xy(points):
    """Same idea as features.normalize, but with x and y only. Must match index.html."""
    points = points - points[0]
    biggest = np.abs(points).max()
    return (points / biggest if biggest > 0 else points).flatten()


def mirror(points):
    flipped = points.copy()
    flipped[:, 0] = 1 - flipped[:, 0]
    return flipped


def with_mirrors(points_list, labels):
    return list(points_list) + [mirror(p) for p in points_list], np.concatenate([labels, labels])


def augment(points_list, labels, copies=3, seed=0):
    rng = np.random.default_rng(seed)
    out_x, out_y = [], []
    for points, label in zip(points_list, labels):
        out_x.append(normalize_xy(points))
        out_y.append(label)
        for _ in range(copies):
            angle = np.radians(rng.uniform(-20, 20))
            turn = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
            stretch = [rng.uniform(0.85, 1.15), rng.uniform(0.85, 1.15)]
            moved = (points - points[0]) @ turn.T * stretch + rng.normal(0, 0.004, points.shape)
            out_x.append(normalize_xy(moved))
            out_y.append(label)
    return np.array(out_x), np.array(out_y)


labels = []
hands = []
# dataset_all.csv (everyone: owner + volunteers) if import_contributions.py made it, else data.csv (owner only)
ALL = os.path.exists("dataset_all.csv")
with open("dataset_all.csv" if ALL else "data.csv") as file:
    for row in csv.reader(file):
        row = row[3:] if ALL else row  # skip participant, hand, experience
        labels.append(row[0])
        hands.append(np.array(row[1:], float).reshape(21, 3)[:, :2])  # keep x, y
print(f"Training on {len(hands)} samples from {'dataset_all.csv' if ALL else 'data.csv'}")
labels = np.array(labels)

train_hands, test_hands, train_labels, test_labels = train_test_split(
    hands, labels, test_size=0.2, stratify=labels, random_state=42
)
X, y = augment(*with_mirrors(train_hands, train_labels))
model = MLPClassifier(hidden_layer_sizes=(96,), max_iter=1500, random_state=42).fit(X, y)
accuracy = model.score([normalize_xy(h) for h in test_hands] + [normalize_xy(mirror(h)) for h in test_hands],
                       np.concatenate([test_labels, test_labels]))
print(f"Accuracy on samples the model never saw: {accuracy:.1%}")

X, y = augment(*with_mirrors(hands, labels))  # final model learns from every sample
model = MLPClassifier(hidden_layer_sizes=(96,), max_iter=1500, random_state=42).fit(X, y)
web_model = {
    "features": "xy",
    "letters": [str(letter) for letter in model.classes_],
    "layers": [
        {"weights": w.round(6).tolist(), "biases": b.round(6).tolist()}
        for w, b in zip(model.coefs_, model.intercepts_)
    ],
}
with open("docs/model.json", "w") as file:
    json.dump(web_model, file)
print("Saved docs/model.json")
