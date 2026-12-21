"""Why do some letters fail completely for some people? Saves docs/failure_analysis.json and docs/analysis/failures.png.

Run after evaluate.py:  .venv\\Scripts\\python.exe analyze_failures.py      (about 5 minutes)

For every person-letter pair that fails in the "new person" test (fewer than half the frames right), and for
the owner's U take that failed in the "new take" test, it reports
- what the letter is read as instead
- how this person's hand differs from everyone else's hand for the same letter, in a few measures that
  matter for similar letters: the spread between index and middle finger (U vs V), how bent the index
  finger is (X), which way the hand points (G vs Q, K vs P), and where the thumb tip is
- a picture: this person's average hand (red) over everyone else's average hand (blue)
"""
import json
import os
from collections import Counter

import numpy as np

import signmodel

FAIL = 0.5
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12), (9, 13),
         (13, 14), (14, 15), (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)]


def canonical(hand, left):
    """Wrist at 0, wrist-to-middle-knuckle length 1, left hands mirrored to look like right hands."""
    q = np.array(hand, float)[:, :2]
    q = q - q[0]
    q /= np.linalg.norm(q[9]) or 1.0
    if left:
        q[:, 0] = -q[:, 0]
    return q


def angle(u, v):
    return float(np.degrees(np.arccos(np.clip(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1))))


def measures(q):
    """A few readable numbers about one canonical hand."""
    up = np.array([0.0, -1.0])
    d = q[9]
    direction = float(np.degrees(np.arctan2(d[0], -d[1])))  # 0 = pointing up, 90 = to the right, 180 = down
    return {
        "hand_direction_deg": direction,
        "index_middle_spread_deg": angle(q[8] - q[5], q[12] - q[9]),
        "index_bend_deg": 180 - angle(q[5] - q[6], q[7] - q[6]),  # 0 = straight
        "index_direction_deg": float(np.degrees(np.arctan2((q[8] - q[5])[0], -(q[8] - q[5])[1]))),
        "thumb_tip_x": float(q[4][0]), "thumb_tip_y": float(q[4][1]),
    }


def describe(mine, others):
    """Mean measures for this person vs. everyone else, and the biggest differences in plain words.
    others: a list of groups (one per person), averaged per person first so the owner's many frames don't dominate."""
    a = {k: float(np.mean([m[k] for m in mine])) for k in mine[0]}
    b = {k: float(np.mean([np.mean([m[k] for m in g]) for g in others])) for k in mine[0]}
    words = {"hand_direction_deg": "hand direction", "index_middle_spread_deg": "index–middle spread",
             "index_bend_deg": "index finger bend", "index_direction_deg": "index finger direction"}
    notes = [f"{words[k]} {a[k]:.0f}° vs {b[k]:.0f}°" for k in words if abs(a[k] - b[k]) >= 15]
    thumb = np.hypot(a["thumb_tip_x"] - b["thumb_tip_x"], a["thumb_tip_y"] - b["thumb_tip_y"])
    if thumb >= 0.25:
        notes.append(f"thumb tip {thumb:.2f} hand-lengths away from where others put it")
    return a, b, notes


def main():
    people = signmodel.load_people()
    ev = json.load(open("docs/evaluation.json"))
    pairs = [(r["participant"], L) for r in ev["new_person"]["results"] for L in r["letters_failing"]]
    canon = {n: [canonical(h, p["hand"] == "left") for h in p["hands"]] for n, p in people.items()}

    out, panels, models = [], [], {}
    for person, letter in pairs:
        if person not in models:  # the same model as test 1: trained on everyone except this person
            hands = [h for n, p in people.items() if n != person for h in p["hands"]]
            labels = [L for n, p in people.items() if n != person for L in p["labels"]]
            models[person] = signmodel.fit(hands, np.array(labels))
            print(f"trained without {person}", flush=True)
        p = people[person]
        idx = [i for i, L in enumerate(p["labels"]) if L == letter]
        pred = models[person].predict(signmodel.features([p["hands"][i] for i in idx]))
        read_as = Counter(pred).most_common(3)
        mine = [canon[person][i] for i in idx]
        others = [[canon[n][i] for i, L in enumerate(q["labels"]) if L == letter] for n, q in people.items() if n != person]
        a, b, notes = describe([measures(q) for q in mine], [[measures(q) for q in g] for g in others])
        out.append({"person": person, "letter": letter, "frames": len(idx),
                    "read_as": {k: round(v / len(idx), 3) for k, v in read_as},
                    "this_person": {k: round(v, 2) for k, v in a.items()}, "everyone_else": {k: round(v, 2) for k, v in b.items()},
                    "differences": notes})
        panels.append((f"{person} · {letter} → read as {read_as[0][0]} ({read_as[0][1] / len(idx):.0%})",
                       np.mean(mine, 0), np.mean([np.mean(g, 0) for g in others], 0), "everyone else (each person counts once)"))
        print(f"{person} {letter}: read as {', '.join(f'{k} {v / len(idx):.0%}' for k, v in read_as)}; {'; '.join(notes) or 'no big difference in these measures'}", flush=True)

    # the owner's U take that failed in the "new take" test: compare it with the owner's other U take
    owner = people["P-OWNER"]
    u_takes = list(dict.fromkeys(t for t, L in zip(owner["takes"], owner["labels"]) if L == "U"))
    take_info = None
    if len(u_takes) >= 2:
        frames = {t: [canon["P-OWNER"][i] for i, (tt, L) in enumerate(zip(owner["takes"], owner["labels"])) if tt == t] for t in u_takes}
        bad, good = u_takes[1], u_takes[0]
        a, b, notes = describe([measures(q) for q in frames[bad]], [[measures(q) for q in frames[good]]])
        take_info = {"letter": "U", "failed_take_frames": len(frames[bad]), "other_take_frames": len(frames[good]),
                     "failed_take": {k: round(v, 2) for k, v in a.items()}, "other_take": {k: round(v, 2) for k, v in b.items()},
                     "differences": notes}
        panels.append(("P-OWNER · U, the failed take vs. the good take", np.mean(frames[bad], 0), np.mean(frames[good], 0), "owner's other U take"))
        print(f"owner's U takes: {'; '.join(notes) or 'no big difference in these measures'}", flush=True)

    os.makedirs("docs/analysis", exist_ok=True)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cols = 4
    rows = (len(panels) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.2, rows * 3.5))
    for ax in np.ravel(axes):
        ax.axis("off")
    for ax, (title, red, blue, blue_label) in zip(np.ravel(axes), panels):
        for hand, color, label in ((blue, "#2563eb", blue_label), (red, "#dc2626", "this person / take")):
            for i, j in BONES:
                ax.plot([hand[i, 0], hand[j, 0]], [hand[i, 1], hand[j, 1]], color=color, lw=2.2, alpha=0.85)
            ax.scatter(hand[:, 0], hand[:, 1], s=10, color=color, label=label, zorder=3)
        ax.set_aspect("equal"); ax.invert_yaxis()
        ax.set_title(title, fontsize=9)
        ax.legend(fontsize=7, loc="lower left", frameon=False)
    fig.suptitle("Average hand shapes: red = the failing person (or take), blue = everyone else (or the good take)", fontsize=10)
    fig.tight_layout()
    fig.savefig("docs/analysis/failures.png", dpi=110)
    with open("docs/failure_analysis.json", "w") as file:
        json.dump({"failing_pairs": out, "owner_u_takes": take_info,
                   "measures": {"hand_direction_deg": "0 = pointing up, 90 = sideways, 180 = down (left hands mirrored)",
                                "index_middle_spread_deg": "angle between index and middle finger",
                                "index_bend_deg": "0 = index finger straight",
                                "thumb_tip_x/y": "thumb tip position in hand-lengths from the wrist"}}, file, indent=1)
    print("Saved docs/failure_analysis.json and docs/analysis/failures.png")


if __name__ == "__main__":
    main()
