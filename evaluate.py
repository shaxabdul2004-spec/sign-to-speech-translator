"""Measure the letter model honestly and save the numbers to docs/evaluation.json.

Run:  .venv\\Scripts\\python.exe evaluate.py      (about 15-20 minutes)

Uses dataset_all.csv (you + volunteers, from import_contributions.py), or data.csv if that is missing.
Every test trains the same model as the app (signmodel.fit) on some samples and tests it on others.
What matters is WHICH samples are held back:

1. New person (the headline): train on everyone except one person, test on that person, repeat for
   each person. This is what a new user can expect.
2. More people helps: the owner-only model vs. the model trained on everyone else, on each volunteer.
3. Same people, new moment: each person's frames of each letter are cut into 5 blocks in recording
   order; test on one block, train on the other four. No test frame has its neighbour in training.
4. Random frames (for comparison only): a random 20% of frames. The camera records about 30 frames a
   second, so most test frames have a near-identical neighbour in the training set. This number is
   inflated, and is shown only to explain why the first three tests are needed.
"""
import json
from collections import Counter

import numpy as np
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

import signmodel

OWNER = "P-OWNER"
BLOCKS = 5

people = signmodel.load_people()
names = list(people)
all_hands = [h for p in people.values() for h in p["hands"]]
all_labels = np.array([L for p in people.values() for L in p["labels"]])
all_person = np.array([name for name, p in people.items() for _ in p["labels"]])
letters = sorted(set(all_labels))


def accuracy(model, hands, labels):
    return float((model.predict(signmodel.features(hands)) == np.asarray(labels)).mean())


def r4(x):
    return round(float(x), 4)


def near_duplicates():
    """Frames whose every coordinate is within 0.01 of the frame recorded just before (same person, same letter)."""
    count = 0
    for p in people.values():
        for i in range(1, len(p["labels"])):
            if p["labels"][i] == p["labels"][i - 1] and np.abs(p["hands"][i] - p["hands"][i - 1]).max() < 0.01:
                count += 1
    return count


def new_person():
    """1. Train on everyone except one person, test on that person."""
    results, truth_all, pred_all, models = [], [], [], {}
    for test in names:
        train = all_person != test
        model = signmodel.fit([h for h, k in zip(all_hands, train) if k], all_labels[train])
        models[test] = model
        info = people[test]
        truth = np.array(info["labels"])
        known = np.isin(truth, model.classes_)  # a letter nobody else recorded cannot be tested
        pred = model.predict(signmodel.features([h for h, k in zip(info["hands"], known) if k]))
        truth = truth[known]
        acc = float((pred == truth).mean())
        truth_all += list(truth); pred_all += list(pred)
        results.append({"participant": test, "hand": info["hand"], "experience": info["experience"], "samples": int(known.sum()),
                        "accuracy": r4(acc), "per_letter": {L: round(float((pred[truth == L] == L).mean()), 3) for L in sorted(set(truth))}})
        print(f"  1. trained without {test:8} -> {acc:.1%} on {test} ({known.sum()} samples)", flush=True)
    accs = [r["accuracy"] for r in results]
    p, r, f, n = precision_recall_fscore_support(truth_all, pred_all, labels=letters, zero_division=0)
    confusions = Counter((a, b) for a, b in zip(truth_all, pred_all) if a != b)
    summary = {"people": len(results), "mean_accuracy": r4(np.mean(accs)), "worst_accuracy": r4(min(accs)), "best_accuracy": r4(max(accs)),
               "results": results,
               "per_letter": {L: {"precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3), "f1": round(float(f[i]), 3), "samples": int(n[i])}
                              for i, L in enumerate(letters)},
               "top_confusions": [{"true": a, "predicted": b, "count": c} for (a, b), c in confusions.most_common(8)]}
    print(f"1. New person: mean {summary['mean_accuracy']:.1%} (worst {summary['worst_accuracy']:.1%}, best {summary['best_accuracy']:.1%})", flush=True)
    return summary, models


def more_people(new_person_summary):
    """2. Does data from more people help? Owner-only model vs. everyone-else model, on each volunteer."""
    volunteers = [n for n in names if n != OWNER]
    if OWNER not in people or not volunteers:
        return None
    owner = people[OWNER]
    model = signmodel.fit(owner["hands"], np.array(owner["labels"]))
    owner_only = {}
    for v in volunteers:
        keep = np.isin(people[v]["labels"], model.classes_)
        owner_only[v] = r4(accuracy(model, [h for h, k in zip(people[v]["hands"], keep) if k], np.array(people[v]["labels"])[keep]))
    everyone_else = {r["participant"]: r["accuracy"] for r in new_person_summary["results"] if r["participant"] in volunteers}
    out = {"volunteers": volunteers, "owner_only": owner_only, "everyone_else": everyone_else,
           "mean_owner_only": r4(np.mean(list(owner_only.values()))), "mean_everyone_else": r4(np.mean(list(everyone_else.values())))}
    print(f"2. More people: owner only {out['mean_owner_only']:.1%} -> everyone else {out['mean_everyone_else']:.1%} on volunteers", flush=True)
    return out


def same_people_new_moment():
    """3. Cut each person's frames of each letter into blocks in recording order; test on one block at a time."""
    block = np.zeros(len(all_labels), int)
    start = 0
    for name in names:
        labels = np.array(people[name]["labels"])
        for L in sorted(set(labels)):
            idx = np.flatnonzero(labels == L) + start
            for b, part in enumerate(np.array_split(idx, BLOCKS)):
                block[part] = b
        start += len(labels)
    folds, per_person = [], {n: [] for n in names}
    for b in range(BLOCKS):
        test = block == b
        model = signmodel.fit([h for h, k in zip(all_hands, ~test) if k], all_labels[~test])
        pred = model.predict(signmodel.features([h for h, k in zip(all_hands, test) if k]))
        folds.append(float((pred == all_labels[test]).mean()))
        for n in names:
            mine = all_person[test] == n
            per_person[n].append(float((pred[mine] == all_labels[test][mine]).mean()))
        print(f"  3. block {b + 1}/{BLOCKS}: {folds[-1]:.1%}", flush=True)
    out = {"blocks": BLOCKS, "mean_accuracy": r4(np.mean(folds)), "std": r4(np.std(folds)),
           "per_person": {n: r4(np.mean(v)) for n, v in per_person.items()}}
    print(f"3. Same people, new moment: {out['mean_accuracy']:.1%} ± {out['std']:.1%}", flush=True)
    return out


def random_frames():
    """4. For comparison only: a random 20% of frames (inflated by near-identical neighbouring frames)."""
    idx = np.arange(len(all_labels))
    tr, te = train_test_split(idx, test_size=0.2, stratify=all_labels, random_state=42)
    model = signmodel.fit([all_hands[i] for i in tr], all_labels[tr])
    acc = accuracy(model, [all_hands[i] for i in te], all_labels[te])
    print(f"4. Random frames (inflated): {acc:.1%}", flush=True)
    return {"accuracy": r4(acc), "test_samples": int(len(te)),
            "note": "Inflated: most test frames have a near-identical neighbouring frame in the training set. For comparison only."}


counts = Counter(all_labels)
dataset = {
    "people": len(people),
    "samples": int(len(all_labels)),
    "letters": len(letters),
    "near_duplicate_frames": near_duplicates(),
    "participants": [{"participant": n, "hand": p["hand"], "experience": p["experience"], "samples": len(p["labels"]),
                      "letters": len(set(p["labels"]))} for n, p in people.items()],
    "per_letter": {L: int(counts[L]) for L in letters},
    "features_per_sample": 42,
}
print(f"{dataset['samples']} samples from {dataset['people']} people; {dataset['near_duplicate_frames']} frames are near-copies of the frame before")
pi, _ = new_person() if len(people) >= 2 else (None, None)
out = {
    "dataset": dataset,
    "model": {"type": "neural network (MLP)", "inputs": 42, "hidden": signmodel.HIDDEN, "outputs": len(letters),
              "file": "docs/model.json", "used_by": ["web app", "desktop app"]},
    "new_person": pi,
    "more_people": more_people(pi) if pi else None,
    "same_people_new_moment": same_people_new_moment(),
    "random_frames": random_frames(),
}
with open("docs/evaluation.json", "w") as file:
    json.dump(out, file, indent=1)
print("Saved docs/evaluation.json")
