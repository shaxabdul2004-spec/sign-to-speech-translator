"""J and Z: the letters drawn in the air. The Python copy of the movement rules in docs/core.js.

Used by evaluate_motion.py (to measure the rules on recorded tries) and by the desktop app (engine.py).
tests/test_web.py checks that this file and docs/core.js give the same answers.

J: only the little finger is straight, and its tip draws a hook (down, then sideways) within 1.8 s.
Z: the index finger points, and its tip goes across at least twice while moving down, within 3 s.
"""
import math

# The current settings. Z was changed after volunteer tests: the old rule caught 1 of 10 Z tries.
CURRENT = {"share": 0.7, "j_path": 1.4, "j_drop": 0.5, "j_side": 0.3,
           "z_share": 0.5, "z_stroke": 0.3, "z_height": 0.35, "z_strokes": 2}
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
    """How many times the points go across (left or right) by more than 'minimum'. Across-back-across = 3."""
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


def frame_info(t, pts):
    """What the rules need from one camera frame: time (ms), finger shape, index tip, little-finger tip, hand size."""
    return (t, finger_shape(pts), tuple(pts[8][:2]), tuple(pts[20][:2]), dist(pts[0], pts[9]))


def check(info, t_end, s=CURRENT):
    """Is a J or Z finished at time t_end? info: frame_info() tuples up to t_end, oldest first."""
    every = [x for x in info if t_end - x[0] <= Z_WINDOW_MS]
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
        return None
    size = sum(x[4] for x in every) / len(every)
    if sum(x[1] == "index" for x in every) >= len(every) * s["z_share"]:
        tips = [x[2] for x in every]
        height = max(p[1] for p in tips) - min(p[1] for p in tips)
        if sideways_strokes(tips, s["z_stroke"] * size) >= s["z_strokes"] and height > s["z_height"] * size:
            return "Z"
    return None


def detect(frames, s=CURRENT):
    """A whole recorded try ([{t, pts}]) -> "J", "Z" or None, checking after every frame like the app does."""
    info = []
    for f in frames:
        info.append(frame_info(f["t"], f["pts"]))
        found = check(info, f["t"], s)
        if found:
            return found
    return None
