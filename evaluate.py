"""Measure the letter model honestly and save the numbers to docs/evaluation.json.

Run:  .venv\\Scripts\\python.exe evaluate.py      (about 25 minutes)

Uses the open dataset in data/ (made by import_contributions.py), so anyone can reproduce it.
Every test trains the same model as the app (signmodel.fit) on some samples and tests it on others.
What matters is WHICH samples are held back. The camera records about 30 frames a second, so frames from
one continuous hold of a letter (a "take") are near-copies of each other: a fair test never has frames
of the same take in both training and testing.

1. New person (the headline): train on everyone except one person, test on that person, for each person.
   Also per letter: a new user does not get random errors, some letters fail completely.
2. Camera fix: test 1 again without the camera-shape correction, to show what the fix changed.
3. More people helps: the owner-only model vs. the model trained on everyone else, on each volunteer.
4. New take of a known person: the owner recorded 9 letters more than once; each take is tested by a model
   trained on everything else (including the owner's other takes of that letter).
5. Random frames (for comparison only): a random 20% of frames. Inflated, because almost every test frame
   has a near-copy from the same take in the training set.
"""
import json
from collections import Counter

import numpy as np
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split

import signmodel

OWNER = "P-OWNER"
FAIL = 0.5   # a letter "fails" for a person if fewer than half of its frames are read right

people = signmodel.load_people()
names = list(people)
all_hands = [h for p in people.values() for h in p["hands"]]
all_labels = np.array([L for p in people.values() for L in p["labels"]])
all_person = np.array([name for name, p in people.items() for _ in p["labels"]])
all_take = np.array([f"{name}/{t}" for name, p in people.items() for t in p["takes"]])
letters = sorted(set(all_labels))


def accuracy(model, hands, labels):
    return float((model.predict(signmodel.features(hands)) == np.asarray(labels)).mean())


def r4(x):
    return round(float(x), 4)


def near_duplicates():
    """Frames whose every coordinate is within 0.01 of the frame recorded just before (same person, same letter)."""
    count = 0
    for p in signmodel.load_people(correct_shape=False).values():  # as the camera reported them
        for i in range(1, len(p["labels"])):
            if p["labels"][i] == p["labels"][i - 1] and np.abs(p["hands"][i] - p["hands"][i - 1]).max() < 0.01:
                count += 1
    return count


def new_person(group=None, hands=None, label="1. New person"):
    """1. Train on everyone except one person, test on that person."""
    group = group or people
    hands = hands or all_hands
    results, truth_all, pred_all, models = [], [], [], {}
    for test in names:
        train = all_person != test
        model = signmodel.fit([h for h, k in zip(hands, train) if k], all_labels[train])
        models[test] = model
        info = group[test]
        truth = np.array(info["labels"])
        known = np.isin(truth, model.classes_)  # a letter nobody else recorded cannot be tested
        pred = model.predict(signmodel.features([h for h, k in zip(info["hands"], known) if k]))
        truth = truth[known]
        acc = float((pred == truth).mean())
        truth_all += list(truth); pred_all += list(pred)
        per_letter = {L: round(float((pred[truth == L] == L).mean()), 3) for L in sorted(set(truth))}
        failing = sorted(L for L, a in per_letter.items() if a < FAIL)
        results.append({"participant": test, "hand": info["hand"], "experience": info["experience"], "samples": int(known.sum()),
                        "takes": len(set(info["takes"])), "accuracy": r4(acc), "letters_failing": failing, "per_letter": per_letter})
        print(f"  {label}: trained without {test:8} -> {acc:.1%} on {test}; failing letters: {' '.join(failing) or 'none'}", flush=True)
    accs = [r["accuracy"] for r in results]
    p, r, f, n = precision_recall_fscore_support(truth_all, pred_all, labels=letters, zero_division=0)
    confusions = Counter((a, b) for a, b in zip(truth_all, pred_all) if a != b)
    summary = {"people": len(results), "mean_accuracy": r4(np.mean(accs)), "worst_accuracy": r4(min(accs)), "best_accuracy": r4(max(accs)),
               "results": results,
               "per_letter": {L: {"precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3), "f1": round(float(f[i]), 3), "samples": int(n[i])}
                              for i, L in enumerate(letters)},
               "top_confusions": [{"true": a, "predicted": b, "count": c} for (a, b), c in confusions.most_common(8)],
               "letters_failing_total": sum(len(r["letters_failing"]) for r in results),
               "people_with_failing_letters": sum(bool(r["letters_failing"]) for r in results)}
    print(f"{label}: mean {summary['mean_accuracy']:.1%} (worst {summary['worst_accuracy']:.1%}, best {summary['best_accuracy']:.1%})", flush=True)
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
    print(f"3. More people: owner only {out['mean_owner_only']:.1%} -> everyone else {out['mean_everyone_else']:.1%} on volunteers", flush=True)
    return out


def new_take():
    """4. The owner's letters with 2 or more takes: test each take with a model trained on everything else."""
    owner = all_person == OWNER
    multi = {}
    for L in letters:
        takes = list(dict.fromkeys(all_take[owner & (all_labels == L)]))
        if len(takes) > 1:
            multi[L] = takes
    per_letter = {L: [] for L in multi}
    rounds = max(len(t) for t in multi.values()) if multi else 0
    for k in range(rounds):  # round k holds out the k-th take of every such letter at once
        test = np.isin(all_take, [t[k] for t in multi.values() if len(t) > k])
        model = signmodel.fit([h for h, keep in zip(all_hands, ~test) if keep], all_labels[~test])
        for L, takes in multi.items():
            if len(takes) > k:
                mine = all_take == takes[k]
                per_letter[L].append(round(accuracy(model, [h for h, keep in zip(all_hands, mine) if keep], all_labels[mine]), 3))
        print(f"  4. new take, round {k + 1}/{rounds} done", flush=True)
    every = [a for v in per_letter.values() for a in v]
    out = {"letters": len(multi), "takes": len(every), "mean_accuracy": r4(np.mean(every)), "worst_take": r4(min(every)),
           "per_letter": per_letter}
    print(f"4. New take (owner, {len(multi)} letters, {len(every)} takes): mean {out['mean_accuracy']:.1%}, worst take {out['worst_take']:.1%}", flush=True)
    return out


def random_frames():
    """4. For comparison only: a random 20% of frames (inflated by near-identical neighbouring frames)."""
    idx = np.arange(len(all_labels))
    tr, te = train_test_split(idx, test_size=0.2, stratify=all_labels, random_state=42)
    model = signmodel.fit([all_hands[i] for i in tr], all_labels[tr])
    acc = accuracy(model, [all_hands[i] for i in te], all_labels[te])
    print(f"5. Random frames (inflated): {acc:.1%}", flush=True)
    return {"accuracy": r4(acc), "test_samples": int(len(te)),
            "note": "Inflated: almost every test frame has a near-copy from the same take in the training set. For comparison only."}


counts = Counter(all_labels)
dataset = {
    "people": len(people),
    "samples": int(len(all_labels)),
    "takes": len(set(all_take)),
    "letters": len(letters),
    "near_duplicate_frames": near_duplicates(),
    "participants": [{"participant": n, "hand": p["hand"], "experience": p["experience"], "samples": len(p["labels"]),
                      "takes": len(set(p["takes"])), "letters": len(set(p["labels"])), "camera_aspect": round(p["aspect"], 2)}
                     for n, p in people.items()],
    "per_letter": {L: int(counts[L]) for L in letters},
    "features_per_sample": 42,
}
print(f"{dataset['samples']} frames in {dataset['takes']} takes from {dataset['people']} people; "
      f"{dataset['near_duplicate_frames']} frames are near-copies of the frame before")
pi, _ = new_person()
raw = signmodel.load_people(correct_shape=False)
before, _ = new_person(raw, [h for p in raw.values() for h in p["hands"]], label="2. Without camera fix")
out = {
    "dataset": dataset,
    "model": {"type": "neural network (MLP)", "inputs": 42, "hidden": signmodel.HIDDEN, "outputs": len(letters),
              "file": "docs/model.json", "used_by": ["web app", "desktop app"]},
    "new_person": pi,
    "camera_fix": {"before": {r["participant"]: r["accuracy"] for r in before["results"]}, "mean_before": before["mean_accuracy"],
                   "failing_before": before["letters_failing_total"],
                   "after": {r["participant"]: r["accuracy"] for r in pi["results"]}, "mean_after": pi["mean_accuracy"],
                   "failing_after": pi["letters_failing_total"]},
    "more_people": more_people(pi),
    "new_take": new_take(),
    "random_frames": random_frames(),
}
with open("docs/evaluation.json", "w") as file:
    json.dump(out, file, indent=1)
print("Saved docs/evaluation.json")
