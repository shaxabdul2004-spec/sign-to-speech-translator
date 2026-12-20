"""Measure how well both models work and save the numbers to docs/evaluation.json.

Run:  .venv\\Scripts\\python.exe evaluate.py

What it reports:
- the dataset (samples per letter)
- web model (small neural network, x/y only) and desktop model (Random Forest, x/y/z):
  accuracy on a held-out 20% test split, on the same hands mirrored (left hand),
  and 5-fold cross-validation
- precision / recall / F1 for every letter, and the most common mix-ups

- if dataset_all.csv exists (from import_contributions.py): a participant-independent test,
  training on everyone except one person and testing on that person (the honest number)

Important: the first three numbers use one person's recordings, and the test split is
drawn from the same recording sessions, so these numbers are an upper bound.
They do not show how well the app works for other people.
"""
import csv
import json
import os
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


def participant_independent():
    """The honest test: train on everyone except one person, test on that person, repeat.

    Needs dataset_all.csv from import_contributions.py with at least 2 people.
    Each person's result shows how well the app would work for a new user it has never seen.
    """
    if not os.path.exists("dataset_all.csv"):
        print("Participant-independent test: skipped (no dataset_all.csv yet - run import_contributions.py)")
        return None
    people = {}
    for r in csv.reader(open("dataset_all.csv")):
        if len(r) == 67:
            people.setdefault(r[0], {"hand": r[1], "experience": r[2], "labels": [], "hands": []})
            people[r[0]]["labels"].append(r[3])
            people[r[0]]["hands"].append(np.array(r[4:], float).reshape(21, 3)[:, :2])
    if len(people) < 2:
        print(f"Participant-independent test: skipped (only {len(people)} person in dataset_all.csv)")
        return None
    results, confusions = [], Counter()
    for test_person, info in people.items():
        train_h, train_y = [], []
        for person, other in people.items():
            if person != test_person:
                train_h += other["hands"]; train_y += other["labels"]
        model = web_fit(train_h, np.array(train_y))
        truth = np.array(info["labels"])
        known = np.isin(truth, model.classes_)  # letters nobody else recorded cannot be tested
        pred = model.predict(web_x([h for h, k in zip(info["hands"], known) if k]))
        acc = float((pred == truth[known]).mean()) if known.any() else float("nan")
        per_letter = {L: round(float((pred[truth[known] == L] == L).mean()), 3) for L in sorted(set(truth[known]))}
        confusions.update((a, b) for a, b in zip(truth[known], pred) if a != b)
        results.append({"participant": test_person, "hand": info["hand"], "experience": info["experience"],
                        "samples": int(known.sum()), "accuracy": round(acc, 4), "per_letter": per_letter})
        print(f"  trained without {test_person:10} -> accuracy on {test_person}: {acc:.1%} ({known.sum()} samples)")
    accs = [r["accuracy"] for r in results]
    summary = {"people": len(results), "mean_accuracy": round(float(np.mean(accs)), 4), "worst_accuracy": round(float(min(accs)), 4),
               "best_accuracy": round(float(max(accs)), 4), "results": results,
               "top_confusions": [{"true": a, "predicted": b, "count": c} for (a, b), c in confusions.most_common(8)]}
    print(f"Participant-independent (web model): mean {summary['mean_accuracy']:.1%}, worst {summary['worst_accuracy']:.1%}, people {len(results)}")
    return summary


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
    "participant_independent": participant_independent(),
}
with open("docs/evaluation.json", "w") as file:
    json.dump(out, file, indent=1)
print("Saved docs/evaluation.json")
