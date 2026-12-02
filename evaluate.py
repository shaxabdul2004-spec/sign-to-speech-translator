"""Measure how well both models work and save the numbers to docs/evaluation.json.

Run:  .venv\\Scripts\\python.exe evaluate.py

What it reports:
- the dataset (samples per letter)
- web model (small neural network, x/y only) and desktop model (Random Forest, x/y/z):
  accuracy on a held-out 20% test split, on the same hands mirrored (left hand),
  and 5-fold cross-validation
- precision / recall / F1 for every letter, and the most common mix-ups

Important: every sample comes from one person in one setting, and the test split is
drawn from the same recording sessions, so these numbers are an upper bound.
They do not show how well the app works for other people.
"""
import csv
import json
from collections import Counter

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.neural_network import MLPClassifier

from features import normalize

exec(open("export_web_model.py", encoding="utf-8-sig").read().split("labels = []")[0])  # normalize_xy, augment, mirror, with_mirrors

rows = list(csv.reader(open("data.csv")))
labels = np.array([r[0] for r in rows])
hands_xyz = [np.array(r[1:], float).reshape(21, 3) for r in rows]
hands_xy = [h[:, :2] for h in hands_xyz]
letters = sorted(set(labels))


def mirror_xyz(h):
    m = h.copy()
    m[:, 0] = 1 - m[:, 0]
    return m


def web_fit(train_hands, train_labels):
    X, y = augment(*with_mirrors(train_hands, train_labels))
    return MLPClassifier(hidden_layer_sizes=(96,), max_iter=1500, random_state=42).fit(X, y)


def web_x(hands):
    return [normalize_xy(h) for h in hands]


def desk_fit(train_hands, train_labels):
    X = [normalize(h) for h in train_hands] + [normalize(mirror_xyz(h)) for h in train_hands]
    return RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42).fit(X, list(train_labels) * 2)


def desk_x(hands):
    return [normalize(h) for h in hands]


def report(name, fit, to_x, hands, mirror_fn):
    idx = np.arange(len(labels))
    tr, te = train_test_split(idx, test_size=0.2, stratify=labels, random_state=42)
    model = fit([hands[i] for i in tr], labels[tr])
    test = [hands[i] for i in te]
    pred = model.predict(to_x(test))
    pred_m = model.predict(to_x([mirror_fn(h) for h in test]))
    p, r, f, n = precision_recall_fscore_support(labels[te], pred, labels=letters, zero_division=0)
    confusions = Counter((a, b) for a, b in zip(np.concatenate([labels[te], labels[te]]), np.concatenate([pred, pred_m])) if a != b)

    folds = []
    for ftr, fte in StratifiedKFold(5, shuffle=True, random_state=0).split(idx, labels):
        m = fit([hands[i] for i in ftr], labels[ftr])
        folds.append(float((m.predict(to_x([hands[i] for i in fte])) == labels[fte]).mean()))

    result = {
        "test_samples": int(len(te)),
        "accuracy": round(float((pred == labels[te]).mean()), 4),
        "accuracy_mirrored": round(float((pred_m == labels[te]).mean()), 4),
        "cv5_mean": round(float(np.mean(folds)), 4),
        "cv5_std": round(float(np.std(folds)), 4),
        "per_letter": {L: {"precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3), "f1": round(float(f[i]), 3), "test_samples": int(n[i])} for i, L in enumerate(letters)},
        "top_confusions": [{"true": a, "predicted": b, "count": c} for (a, b), c in confusions.most_common(6)],
    }
    print(f"{name}: test {result['accuracy']:.1%}, mirrored {result['accuracy_mirrored']:.1%}, "
          f"5-fold {result['cv5_mean']:.1%} ± {result['cv5_std']:.1%}; mix-ups {[(c['true'], c['predicted'], c['count']) for c in result['top_confusions']]}")
    return result


counts = Counter(labels)
out = {
    "dataset": {
        "samples": len(labels),
        "letters": len(letters),
        "per_letter": {L: counts[L] for L in letters},
        "features_per_sample": 63,
        "signers": 1,
    },
    "web_model": report("Web model (MLP, x/y)", web_fit, web_x, hands_xy, mirror),
    "desktop_model": report("Desktop model (Random Forest, x/y/z)", desk_fit, desk_x, hands_xyz, mirror_xyz),
}
with open("docs/evaluation.json", "w") as file:
    json.dump(out, file, indent=1)
print("Saved docs/evaluation.json")
