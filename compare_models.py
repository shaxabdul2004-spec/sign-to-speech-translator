"""Which features and which model work best for a NEW person? Saves docs/model_comparison.json.

Run:  .venv\\Scripts\\python.exe compare_models.py      (about 15 minutes, uses all CPU cores)

Every configuration is tested the honest way: train on everyone except one person, test on that person
(leave-one-person-out), for each of the people in data/. To keep it fast, training uses every 3rd frame
of each take (neighbouring frames are near-copies anyway); testing uses every frame.

Compared:
- features: "xy" (what the app uses), "xyz" (adds MediaPipe's depth), "geometry" (distances between
  points, finger bend angles and the hand's direction), "xy+geometry"
- models: the app's small neural network (MLP), logistic regression, support vector machine,
  k-nearest neighbours, random forest
- training tricks for the app's model: without rotated/stretched copies, without mirrored copies, without both

Uncertainty: with only a few people, small differences are noise. The 95% interval comes from a bootstrap
over whole takes (a take = one continuous hold of one letter): the takes of each test person are re-drawn
1,000 times. "Paired" compares each configuration with the app's model on the same takes.
"""
import itertools
import json
import os
import time

import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

import signmodel

STEP = 3            # train on every 3rd frame of a take
BOOT = 1000
FAIL = 0.5
FINGERS = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]]
PAIRS = list(itertools.combinations(range(21), 2))


# ---------- features (all take 21 x 3 points, x already corrected for the camera's shape) ----------
def f_xy(p):
    return signmodel.normalize_xy(p)


def f_xyz(p):
    q = p - p[0]
    biggest = np.abs(q).max()
    return (q / biggest if biggest else q).flatten()


def f_geometry(p):
    q = p[:, :2] - p[0, :2]
    size = np.linalg.norm(q[9]) or 1.0                         # wrist to middle knuckle
    dists = [np.linalg.norm(q[i] - q[j]) / size for i, j in PAIRS]
    angles = []
    for f in FINGERS:                                           # how much each finger joint bends
        chain = [0] + f
        for a, b, c in zip(chain, chain[1:], chain[2:]):
            u, v = q[a] - q[b], q[c] - q[b]
            angles.append(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9))
    direction = np.r_[q[9] / size, (q[8] - q[5]) / size, (q[12] - q[9]) / size]  # where the hand and fingers point
    return np.r_[dists, angles, direction]


def f_both(p):
    return np.r_[f_xy(p), f_geometry(p)]


FEATURES = {"xy": f_xy, "xyz": f_xyz, "geometry": f_geometry, "xy+geometry": f_both}


def mirror(p):
    q = np.array(p, float)
    q[:, 0] = -q[:, 0]
    return q


def augment(points, labels, rng, copies=3):
    """Like signmodel.augment, but keeps the 3D points so any feature can be computed afterwards."""
    out_p, out_y = [], []
    for p, y in zip(points, labels):
        out_p.append(p); out_y.append(y)
        for _ in range(copies):
            a = np.radians(rng.uniform(-20, 20))
            turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
            q = np.array(p, float)
            q[:, :2] = (q[:, :2] - q[0, :2]) @ turn.T * [rng.uniform(0.85, 1.15), rng.uniform(0.85, 1.15)]
            q[:, :2] += rng.normal(0, 0.004, (21, 2))
            out_p.append(q); out_y.append(y)
    return out_p, out_y


MODELS = {
    "neural network (app)": lambda: MLPClassifier(hidden_layer_sizes=(signmodel.HIDDEN,), max_iter=1500, random_state=42),
    "logistic regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=1.0)),
    "support vector machine": lambda: make_pipeline(StandardScaler(), SVC(C=10, gamma="scale")),
    "k-nearest neighbours": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=15)),
    "random forest": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=2, n_jobs=1, random_state=42),
}

CONFIGS = [(f, m, True, True) for f in FEATURES for m in MODELS]
CONFIGS += [("xy", "neural network (app)", False, True), ("xy", "neural network (app)", True, False),
            ("xy", "neural network (app)", False, False)]
BASELINE = ("xy", "neural network (app)", True, True)


def name(cfg):
    f, m, aug, mir = cfg
    tricks = [] if aug and mir else ["no rotated/stretched copies"] * (not aug) + ["no mirrored copies"] * (not mir)
    return f"{m} · {f}" + (f" · {', '.join(tricks)}" if tricks else "")


people = signmodel.load_people()
names = list(people)


def run_fold(cfg, test):
    feat, model_name, aug, mir = cfg
    rng = np.random.default_rng(0)
    pts, ys = [], []
    for n, p in people.items():
        if n == test:
            continue
        for i, (h, y, t) in enumerate(zip(p["hands"], p["labels"], p["takes"])):
            if i % STEP == 0:
                pts.append(h); ys.append(y)
    if mir:
        pts, ys = pts + [mirror(h) for h in pts], ys + ys
    if aug:
        pts, ys = augment(pts, ys, rng)
    f = FEATURES[feat]
    model = MODELS[model_name]().fit(np.array([f(h) for h in pts]), ys)
    tp = people[test]
    known = np.isin(tp["labels"], model.classes_)
    pred = model.predict(np.array([f(h) for h, k in zip(tp["hands"], known) if k]))
    truth = np.array(tp["labels"])[known]
    takes = np.array(tp["takes"])[known]
    return cfg, test, truth, pred, takes


def summarize(results):
    """results: {person: (truth, pred, takes)} -> scores, per-take correctness for the bootstrap."""
    per_person, failing, take_right, per_take = {}, 0, [], {}
    for n, (truth, pred, takes) in results.items():
        per_person[n] = float((truth == pred).mean())
        for L in set(truth):
            failing += (pred[truth == L] == L).mean() < FAIL
        rows = []
        for t in np.unique(takes):
            m = takes == t
            rows.append(((pred[m] == truth[m]).sum(), m.sum()))
            votes = np.unique(pred[m], return_counts=True)
            take_right.append(votes[0][votes[1].argmax()] == truth[m][0])
        per_take[n] = np.array(rows)
    return {"mean": float(np.mean(list(per_person.values()))), "per_person": per_person, "failing": int(failing),
            "takes_right": float(np.mean(take_right))}, per_take


def boot_means(per_take, seed):
    """Bootstrap the mean of per-person accuracy by re-drawing each person's takes (same draws for every config)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(BOOT)
    for n in names:
        rows = per_take[n]
        idx = rng.integers(0, len(rows), (BOOT, len(rows)))
        right, total = rows[idx, 0].sum(1), rows[idx, 1].sum(1)
        out += right / total
    return out / len(names)


def main():
    start = time.time()
    print(f"{len(CONFIGS)} configurations x {len(names)} people = {len(CONFIGS) * len(names)} trainings", flush=True)
    jobs = Parallel(n_jobs=-1, verbose=5)(delayed(run_fold)(c, t) for c in CONFIGS for t in names)
    by_cfg = {}
    for cfg, test, truth, pred, takes in jobs:
        by_cfg.setdefault(cfg, {})[test] = (truth, pred, takes)
    summaries, boots = {}, {}
    for cfg in CONFIGS:
        summaries[cfg], per_take = summarize(by_cfg[cfg])
        boots[cfg] = boot_means(per_take, seed=1)  # same seed: the same takes are re-drawn for every config
    base = boots[BASELINE]
    rows = []
    for cfg in CONFIGS:
        s, b = summaries[cfg], boots[cfg]
        diff = b - base
        rows.append({"name": name(cfg), "features": cfg[0], "model": cfg[1], "augmentation": cfg[2], "mirroring": cfg[3],
                     "accuracy": round(s["mean"], 4), "ci95": [round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4)],
                     "vs_app": round(s["mean"] - summaries[BASELINE]["mean"], 4),
                     "vs_app_ci95": [round(float(np.percentile(diff, 2.5)), 4), round(float(np.percentile(diff, 97.5)), 4)],
                     "failing_pairs": s["failing"], "takes_right": round(s["takes_right"], 4),
                     "per_person": {k: round(v, 4) for k, v in s["per_person"].items()}})
    rows.sort(key=lambda r: -r["accuracy"])
    out = {"what": "Leave-one-person-out accuracy (share of frames) for each configuration; 95% intervals from a bootstrap over takes.",
           "train_every_nth_frame": STEP, "people": names, "bootstrap": BOOT, "baseline": name(BASELINE), "results": rows}
    with open("docs/model_comparison.json", "w") as file:
        json.dump(out, file, indent=1)
    print(f"\n{'configuration':70} {'accuracy':>9} {'95% interval':>15} {'vs app':>8} {'fail':>5} {'takes':>6}")
    for r in rows:
        sig = "" if r["vs_app_ci95"][0] <= 0 <= r["vs_app_ci95"][1] else " *"
        print(f"{r['name'][:70]:70} {r['accuracy']:9.1%} {r['ci95'][0]:7.1%}-{r['ci95'][1]:6.1%} {r['vs_app']:+8.1%}{sig:2} {r['failing_pairs']:4} {r['takes_right']:6.1%}")
    print("* = the difference from the app's model is bigger than the noise (95% bootstrap interval excludes 0)")
    print(f"Saved docs/model_comparison.json in {(time.time() - start) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
