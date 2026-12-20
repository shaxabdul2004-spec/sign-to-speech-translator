"""Validate J and Z: how often does the app catch these movement letters?

Run after import_contributions.py:   .venv\\Scripts\\python.exe evaluate_motion.py
Self-test with made-up movements:     .venv\\Scripts\\python.exe evaluate_motion.py --selftest

It reads motion_all.json (every J and Z try recorded on contribute.html), runs the same movement
rules as the app (a copy of detectMotion in docs/index.html), and reports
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

# The app's current settings (docs/index.html, detectMotion)
# J: last 1.8 s. Z: last 3 s, pointing shape in at least half the frames, at least 2 sideways strokes on every frame's
# fingertip, and a clear vertical drop (changed after volunteer tests: the old rule caught 1 of 10 Z tries)
CURRENT = {"share": 0.7, "j_path": 1.4, "j_drop": 0.5, "j_side": 0.3, "z_share": 0.5, "z_stroke": 0.3, "z_height": 0.35, "z_strokes": 2}
WINDOW_MS, Z_WINDOW_MS = 1800, 3000


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def is_straight(p, tip, joint):
    return dist(p[0], p[tip]) > dist(p[0], p[joint]) * 1.15


def finger_shape(p):
    index, middle, ring, pinky = is_straight(p, 8, 6), is_straight(p, 12, 10), is_straight(p, 16, 14), is_straight(p, 20, 18)
    if pinky and not index and not middle and not ring:
        return "pinky"
    if index and not middle and not ring and not pinky:
        return "index"
    return None


def path_length(points):
    return sum(dist(points[i - 1], points[i]) for i in range(1, len(points)))


def sideways_strokes(points, minimum):
    strokes, direction, extreme, anchor = 0, 0, points[0][0], points[0][0]
    for x, _ in points:
        if direction == 0:
            if abs(x - anchor) > minimum:
                direction, extreme = (1 if x > anchor else -1), x
        elif (x - extreme) * direction > 0:
            extreme = x
        elif abs(extreme - x) > minimum:
            strokes += 1
            direction, extreme = -direction, x
    return strokes + (1 if direction else 0)


def detect(frames, s=CURRENT):
    """Same logic as the app (docs/index.html, detectMotion)."""
    info = [(f["t"], finger_shape(f["pts"]), f["pts"][8][:2], f["pts"][20][:2], dist(f["pts"][0], f["pts"][9])) for f in frames]
    for end in range(len(info)):
        t_end = info[end][0]
        every = [x for x in info[: end + 1] if t_end - x[0] <= Z_WINDOW_MS]
        trail = [x for x in every if t_end - x[0] <= WINDOW_MS]
        if len(trail) >= 10:
            size = sum(x[4] for x in trail) / len(trail)
            pinky = [x[3] for x in trail if x[1] == "pinky"]
            if len(pinky) >= len(trail) * s["share"]:
                drop = max(p[1] for p in pinky) - pinky[0][1]
                side = abs(pinky[-1][0] - pinky[0][0])
                if path_length(pinky) > s["j_path"] * size and drop > s["j_drop"] * size and side > s["j_side"] * size:
                    return "J"
        if len(every) < 6:
            continue
        size = sum(x[4] for x in every) / len(every)
        if sum(x[1] == "index" for x in every) >= len(every) * s["z_share"]:
            tips = [x[2] for x in every]
            height = max(p[1] for p in tips) - min(p[1] for p in tips)
            if sideways_strokes(tips, s["z_stroke"] * size) >= s["z_strokes"] and height > s["z_height"] * size:
                return "Z"
    return None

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
            raw = json.load(open("motion_all.json"))
        except OSError:
            print("No motion_all.json yet: collect files with contribute.html and run import_contributions.py first.")
            return
        tries = [{"participant": t["participant"], "letter": t["letter"], "frames": [{"t": f["t"], "pts": f["pts"]} for f in t["frames"]]}
                 for t in raw if len(t["frames"]) >= 10]
        # the browser saved its own verdict: the Python copy of the rules must agree with it
        same = sum(detect(t["frames"]) == r.get("detected") for t, r in zip(tries, [r for r in raw if len(r["frames"]) >= 10]))
        print(f"Python rules agree with the browser on {same} of {len(tries)} tries" + ("" if same == len(tries) else "  (expected if the tries were recorded before the rules changed; otherwise check the copy of detectMotion)"))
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
