"""The letter model, shared by everything: training, evaluation, the desktop app and the tests.

One model for both apps: a small neural network (42 inputs -> 96 hidden -> 24 letters) saved as
docs/model.json. The website runs it in JavaScript (docs/core.js), the desktop app runs it here with
numpy (predict_proba), and tests/test_web.py checks that both give the same answers.

Input: the 21 hand points from MediaPipe, x and y only (the browser's MediaPipe measures depth
differently, so z is left out). They are moved so the wrist is at 0 and scaled so the biggest
distance is 1, so the hand's position and size in the picture don't matter.
"""
import csv
import json
import os

import numpy as np

HIDDEN = 96          # hidden layer size
AUGMENT_COPIES = 3   # extra slightly turned / stretched copies of every sample


def normalize_xy(points):
    """21 x 2 points -> 42 numbers. Must match normalize() in docs/core.js."""
    points = np.asarray(points, float)[:, :2]
    points = points - points[0]
    biggest = np.abs(points).max()
    return (points / biggest if biggest > 0 else points).flatten()


def mirror(points):
    """The same hand flipped left-right, so a left hand looks like a right hand."""
    flipped = np.array(points, float)
    flipped[:, 0] = 1 - flipped[:, 0]
    return flipped


def with_mirrors(points_list, labels):
    return list(points_list) + [mirror(p) for p in points_list], np.concatenate([labels, labels])


def augment(points_list, labels, copies=AUGMENT_COPIES, seed=0):
    """Every sample, plus copies turned by up to 20 degrees and stretched by up to 15%."""
    rng = np.random.default_rng(seed)
    out_x, out_y = [], []
    for points, label in zip(points_list, labels):
        points = np.asarray(points, float)[:, :2]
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


def fit(hands, labels):
    """Train the network on hands (each 21 x 2 or 21 x 3) and their letters. Learns mirrored copies too."""
    from sklearn.neural_network import MLPClassifier
    X, y = augment(*with_mirrors(hands, np.asarray(labels)))
    return MLPClassifier(hidden_layer_sizes=(HIDDEN,), max_iter=1500, random_state=42).fit(X, y)


def features(hands):
    return np.array([normalize_xy(h) for h in hands])


def to_json(model):
    """The trained network as plain numbers, for docs/model.json."""
    return {
        "features": "xy",
        "letters": [str(letter) for letter in model.classes_],
        "layers": [{"weights": w.round(6).tolist(), "biases": b.round(6).tolist()}
                   for w, b in zip(model.coefs_, model.intercepts_)],
    }


def load(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "model.json")):
    with open(path) as file:
        net = json.load(file)
    net["arrays"] = [(np.array(layer["weights"]), np.array(layer["biases"])) for layer in net["layers"]]
    return net


def predict_proba(net, hand):
    """Chances for every letter in net["letters"]. Same maths as predict() in docs/core.js."""
    a = normalize_xy(hand)
    for n, (w, b) in enumerate(net["arrays"]):
        a = a @ w + b
        if n < len(net["arrays"]) - 1:
            a = np.maximum(a, 0)
    e = np.exp(a - a.max())
    return e / e.sum()


def load_people(prefer_all=True):
    """Every recorded sample, grouped by person, in recording order.

    dataset_all.csv (made by import_contributions.py: owner + volunteers) if it exists, else data.csv (owner only).
    Returns {person: {"hand", "experience", "labels": [...], "hands": [21 x 3 arrays]}}.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    people = {}
    if prefer_all and os.path.exists(os.path.join(here, "dataset_all.csv")):
        for r in csv.reader(open(os.path.join(here, "dataset_all.csv"))):
            if len(r) == 67:
                p = people.setdefault(r[0], {"hand": r[1], "experience": r[2], "labels": [], "hands": []})
                p["labels"].append(r[3])
                p["hands"].append(np.array(r[4:], float).reshape(21, 3))
    else:
        p = people.setdefault("P-OWNER", {"hand": "right", "experience": "learning", "labels": [], "hands": []})
        for r in csv.reader(open(os.path.join(here, "data.csv"))):
            p["labels"].append(r[0])
            p["hands"].append(np.array(r[1:], float).reshape(21, 3))
    return people
