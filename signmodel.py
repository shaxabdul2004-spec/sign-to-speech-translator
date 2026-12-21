"""The letter model, shared by everything: training, evaluation, the desktop app and the tests.

One model for both apps: a small neural network (42 inputs -> 96 hidden -> 24 letters) saved as
docs/model.json. The website runs it in JavaScript (docs/core.js), the desktop app runs it here with
numpy (predict_proba), and tests/test_web.py checks that both give the same answers.

Input: the 21 hand points from MediaPipe, x and y only (the browser's MediaPipe measures depth
differently, so z is left out). They are moved so the wrist is at 0 and scaled so the biggest
distance is 1, so the hand's position and size in the picture don't matter.

Camera shape: MediaPipe gives x as a share of the picture's WIDTH and y as a share of its HEIGHT.
In a tall phone picture the same hand gets a much smaller x than in a wide laptop picture, so it
looks squashed. true_shape() multiplies x by width / height first, so the hand keeps its real shape
whatever the camera. Every recording is stored as it came from the camera, with its camera shape in
data/participants.json, and corrected when it is loaded.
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


def true_shape(points, aspect):
    """Multiply x by the picture's width / height, so the hand has its real shape. Same as trueShape() in docs/core.js."""
    p = np.array(points, float)
    p[:, 0] *= aspect
    return p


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
        "shape": "x is multiplied by the picture's width / height before normalising (true_shape)",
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


HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OWNER_ASPECT = 640 / 480  # the owner recorded data.csv with record_data.py: OpenCV's default 640 x 480 camera


def takes_in_order(labels):
    """Number the takes: a new take starts whenever the letter changes in recording order."""
    takes, n = [], 0
    for i, L in enumerate(labels):
        if i and L != labels[i - 1]:
            n += 1
        takes.append(n)
    return takes


def load_people(prefer_all=True, correct_shape=True):
    """Every recorded sample, grouped by person, in recording order.

    data/landmarks.csv (owner + volunteers, made by import_contributions.py) if it exists, else data.csv (owner only).
    Returns {person: {"hand", "experience", "aspect", "labels": [...], "takes": [...], "aspects": [...], "hands": [21 x 3 arrays]}}.
    "takes" numbers the separate recordings: frames with the same take number come from one continuous hold.
    correct_shape=False gives the hands as the camera reported them (only to measure what the camera fix changes).
    """
    people = {}
    landmarks = os.path.join(DATA, "landmarks.csv")
    if prefer_all and os.path.exists(landmarks):
        reader = csv.reader(open(landmarks))
        next(reader)  # header: participant, hand, experience, round, take, aspect, label, x0, y0, z0, ...
        for r in reader:
            p = people.setdefault(r[0], {"hand": r[1], "experience": r[2], "labels": [], "takes": [], "aspects": [], "hands": []})
            p["takes"].append(int(r[4]))
            p["aspects"].append(float(r[5]))
            p["labels"].append(r[6])
            p["hands"].append(np.array(r[7:], float).reshape(21, 3))
    else:
        p = people.setdefault("P-OWNER", {"hand": "right", "experience": "learning", "labels": [], "takes": [], "aspects": [], "hands": []})
        for r in csv.reader(open(os.path.join(HERE, "data.csv"))):
            if r:
                p["labels"].append(r[0])
                p["hands"].append(np.array(r[1:], float).reshape(21, 3))
        p["takes"] = takes_in_order(p["labels"])
        p["aspects"] = [OWNER_ASPECT] * len(p["labels"])
    for p in people.values():
        p["aspect"] = float(np.median(p["aspects"]))  # the usual camera shape of this person
        if correct_shape:
            p["hands"] = [true_shape(h, a) for h, a in zip(p["hands"], p["aspects"])]
    return people
