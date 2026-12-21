"""Validate J and Z: how often does the app catch these movement letters?

Run after import_contributions.py:   .venv\\Scripts\\python.exe evaluate_motion.py
Self-test with made-up movements:     .venv\\Scripts\\python.exe evaluate_motion.py --selftest

It reads data/motion.json (every J and Z try recorded on contribute.html), corrects each try for the
camera's shape (saved with each try in data/motion.json, like the app does), runs the same movement
rules as the app (motion.py, the Python copy of docs/core.js), and reports
- how many J and Z tries were caught, per letter and per person
- mix-ups (a J read as Z or the other way round)
- a search over the rule settings, suggesting values that catch more tries without mix-ups
Results are saved to docs/motion_evaluation.json.
"""
import itertools
import json
import math
import sys
from collections import defaultdict

from motion import CURRENT, detect  # the rules themselves live in motion.py (same as docs/core.js)


def score(tries, s):
    caught = sum(detect(t["frames"], s) == t["letter"] for t in tries)
    mixed = sum(detect(t["frames"], s) not in (None, t["letter"]) for t in tries)
    return caught, mixed


# ---------- made-up movements for the self-test ----------
def fake_hand(shape, dx=0.0, dy=0.0, size=0.18):
    """A simple right hand: wrist at the bottom, fingers up; 'shape' = which finger is straight."""
    wrist = (0.5 + dx, 0.75 + dy)
    pts = [wrist]
    thumb = [(wrist[0] - 0.05, wrist[1] - 0.04 * k) for k in range(1, 5)]
    pts += thumb
    for n, x in enumerate([-0.06, -0.02, 0.02, 0.06]):
        straight = (shape == "index" and n == 0) or (shape == "pinky" and n == 3)
        base_y = wrist[1] - size
        for k, step in enumerate([0, 0.05, 0.09, 0.12] if straight else [0, 0.02, 0.01, -0.03]):
            pts.append((wrist[0] + x * size / 0.18, base_y - step * size / 0.18 * (1 if straight else 1)))
    return [[round(px, 5), round(py, 5), 0.0] for px, py in pts]


def fake_try(letter, seconds=2.5, fps=30, scale=1.0):
    frames = []
    n = int(seconds * fps)
    for i in range(n):
        u = i / (n - 1)
        if letter == "J":  # down, then curve sideways
            dx, dy = (0.0, 0.25 * u / 0.6) if u < 0.6 else (0.18 * (u - 0.6) / 0.4, 0.25 + 0.05 * math.sin((u - 0.6) / 0.4 * math.pi))
            shape = "pinky"
        else:  # Z: across, diagonally back, across
            if u < 1 / 3:
                dx, dy = 0.25 * u * 3, 0.0
            elif u < 2 / 3:
                dx, dy = 0.25 - 0.25 * (u - 1 / 3) * 3, 0.15 * (u - 1 / 3) * 3
            else:
                dx, dy = 0.25 * (u - 2 / 3) * 3, 0.15
            shape = "index"
        frames.append({"t": round(i * 1000 / fps), "pts": fake_hand(shape, dx * scale, dy * scale)})
    return {"participant": "SELFTEST", "letter": letter, "frames": frames}


def main():
    if "--selftest" in sys.argv:
        tries = [fake_try(L, scale=s) for L in "JZ" for s in (1.0, 0.8, 0.6, 0.4, 0.25)]
        print("Self-test with made-up movements (5 sizes each, from big to tiny):")
    else:
        try:
            raw = json.load(open("data/motion.json"))
        except OSError:
            print("No data/motion.json yet: collect files with contribute.html and run import_contributions.py first.")
            return
        raw = [t for t in raw if len(t["frames"]) >= 10]
        tries = [{"participant": t["participant"], "letter": t["letter"],
                  "frames": [{"t": f["t"], "pts": [[x * t["aspect"], y] for x, y, *_ in f["pts"]]} for f in t["frames"]]}
                 for t in raw]
        # the browser saved its own verdict when the try was recorded (without the camera-shape correction)
        uncorrected = sum(detect(t["frames"]) == t.get("detected_live") for t in raw)
        print(f"Without the camera-shape correction, the Python rules agree with the browser's live verdict on {uncorrected} of {len(raw)} tries"
              + ("" if uncorrected == len(raw) else " (expected for tries recorded before the rules changed)"))
        caught_raw = sum(detect(t["frames"]) == t["letter"] for t in raw)
        print(f"Caught without the correction: {caught_raw} of {len(raw)}; with it: see below")
    if not tries:
        print("No usable tries.")
        return

    by = defaultdict(lambda: [0, 0])
    for t in tries:
        got = detect(t["frames"])
        by[(t["participant"], t["letter"])][0] += got == t["letter"]
        by[(t["participant"], t["letter"])][1] += 1
    caught, mixed = score(tries, CURRENT)
    print(f"\nCurrent app settings: caught {caught} of {len(tries)} tries ({caught / len(tries):.0%}), mix-ups {mixed}")
    for (person, letter), (c, n) in sorted(by.items()):
        print(f"  {person:10} {letter}: {c}/{n}")

    # search for settings that catch more tries, never allowing more mix-ups
    grid = {"share": [0.6, 0.7], "j_path": [1.2, 1.4], "j_drop": [0.4, 0.5], "j_side": [0.3],
            "z_share": [0.5, 0.6], "z_stroke": [0.25, 0.3, 0.4], "z_height": [0.35, 0.5], "z_strokes": [2, 3]}
    best = (caught, -mixed, CURRENT)
    for values in itertools.product(*grid.values()):
        s = dict(zip(grid.keys(), values))
        c, m = score(tries, s)
        if m <= mixed and (c, -m) > best[:2]:
            best = (c, -m, s)
    c, negm, s = best
    changed = {k: f"{CURRENT[k]} -> {v}" for k, v in s.items() if v != CURRENT[k]}
    print(f"\nBest settings found: caught {c} of {len(tries)} ({c / len(tries):.0%}), mix-ups {-negm}")
    print("  changes:", changed or "none – the current settings are already the best of those tried")
    if len(tries) < 40:
        print("  (few tries: treat suggestions with care – a change that fits a handful of tries may not generalise)")

    out = {"tries": len(tries), "current": {"settings": CURRENT, "caught": caught, "mixups": mixed},
           "best": {"settings": s, "caught": c, "mixups": -negm}, "per_person": {f"{p} {L}": f"{a}/{b}" for (p, L), (a, b) in by.items()},
           "selftest": "--selftest" in sys.argv}
    if "--selftest" not in sys.argv:
        with open("docs/motion_evaluation.json", "w") as file:
            json.dump(out, file, indent=1)
        print("Saved docs/motion_evaluation.json")


if __name__ == "__main__":
    main()
