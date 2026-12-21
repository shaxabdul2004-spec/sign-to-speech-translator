"""Combine your recordings and the volunteers' files from contribute.html into the open dataset in data/.

1. Put every signspeak-data-*.txt (or .json) file you receive into the folder  contributions/
2. Run:  .venv\\Scripts\\python.exe import_contributions.py

It writes (all anonymous: hand-point numbers and a participant code only, as volunteers agreed):
- data/landmarks.csv      one row per camera frame: participant, hand, experience, round, take, aspect (the camera
                          picture's width / height), label, then x, y, z of the 21 hand points exactly as the camera
                          reported them. Frames with the same take number come from one continuous hold of one letter.
                          (data.csv is the owner, "P-OWNER".) A volunteer can record several rounds on different days.
- data/participants.json  per person and round: device type, camera size and where the camera shape came from
- data/motion.json        the J and Z movement tries
The volunteers' original files stay in contributions/, which is not published (they also hold dates and screen sizes).

Camera shape: older volunteer files saved the camera size as "0x0" (a bug, fixed on 2026-12-21). For those, the
shape is estimated from the hand itself: bones do not change length, so the right width / height is the one that
keeps the 3D bone lengths most constant across all frames (estimate_aspect).
"""
import csv
import glob
import json
import os
from collections import Counter

import numpy as np

from signmodel import OWNER_ASPECT, takes_in_order

OWNER = "P-OWNER"
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12), (9, 13),
         (13, 14), (14, 15), (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)]
# On the two recordings whose camera is known (640 x 480, width/height 1.33) the bone-length method gives 1.57 and
# 1.56, so its answer is divided by this before choosing the nearest common camera shape.
ESTIMATE_BIAS = 1.17
COMMON_SHAPES = {"9:16 (tall phone)": 9 / 16, "3:4 (tall phone)": 3 / 4, "4:3": 4 / 3, "16:9": 16 / 9}


def bone_spread(hands, aspect):
    h = np.array(hands, float)
    h[:, :, 0] *= aspect
    h[:, :, 2] *= aspect  # MediaPipe's z uses the same scale as x
    lengths = np.stack([np.linalg.norm(h[:, i] - h[:, j], axis=1) for i, j in BONES], 1)
    lengths /= lengths.sum(1, keepdims=True)
    return float((lengths.std(0) / lengths.mean(0)).mean())


def estimate_aspect(hands):
    """The camera's width / height, from how constant the bone lengths are. Returns (raw estimate, nearest common shape)."""
    grid = np.arange(0.45, 2.2, 0.01)
    raw = float(grid[np.argmin([bone_spread(hands, a) for a in grid])])
    name, value = min(COMMON_SHAPES.items(), key=lambda kv: abs(np.log(kv[1]) - np.log(raw / ESTIMATE_BIAS)))
    return raw, name, value


def camera_aspect(size):
    try:
        w, h = (int(v) for v in size.split("x"))
        return w / h if w and h else None
    except (AttributeError, ValueError):
        return None


def main():
    rows, motion, participants = [], [], {}   # rows: participant, hand, experience, round, take, aspect, label, 63 numbers

    # the owner's recordings (data.csv, made with record_data.py)
    with open("data.csv") as file:
        owner = [r for r in csv.reader(file) if r]
    for take, r in zip(takes_in_order([r[0] for r in owner]), owner):
        rows.append([OWNER, "right", "learning", 1, take, OWNER_ASPECT, r[0], *r[1:]])
    raw, name, _ = estimate_aspect([np.array(r[1:], float).reshape(21, 3) for r in owner])
    participants[OWNER] = {"hand": "right", "experience": "learning", "rounds": [
        {"round": 1, "device": "computer", "camera": "640x480", "aspect": round(OWNER_ASPECT, 4),
         "aspect_source": f"camera size (bone-length check: {raw:.2f} -> {name})"}]}

    files = sorted(glob.glob(os.path.join("contributions", "*.json")) + glob.glob(os.path.join("contributions", "*.txt")))
    for path in files:
        try:
            d = json.load(open(path, encoding="utf-8"))
            p = d["participant"]
            code, hand, exp, rnd = p["code"], p.get("hand", "?"), p.get("experience", "?"), d.get("round", 1)
        except (OSError, ValueError, KeyError) as err:
            print(f"!! skipped {path}: not a SignSpeak data file ({err})")
            continue
        person = participants.setdefault(code, {"hand": hand, "experience": exp, "rounds": []})
        if any(r["round"] == rnd for r in person["rounds"]):
            print(f"!! skipped {path}: round {rnd} of {code} was already imported")
            continue
        device = d.get("device", {})
        cameras = d.get("cameras", {})  # newer files: camera size per letter
        take = 1 + max((r[4] for r in rows if r[0] == code), default=-1)
        mine = []
        for letter, samples in d.get("static", {}).items():  # each letter was recorded as one continuous take
            good = [s for s in samples if len(s) == 64]       # label + 21 points x (x, y, z)
            mine += [[code, hand, exp, rnd, take, camera_aspect(cameras.get(letter)), *s] for s in good]
            take += 1 if good else 0
        if not mine:
            print(f"!! skipped {path}: the file has no hand samples (ask {code} to send it again)")
            if not person["rounds"]:
                del participants[code]
            continue
        raw, name, value = estimate_aspect([np.array(r[7:], float).reshape(21, 3) for r in mine])
        known = camera_aspect(device.get("camera"))
        if all(r[5] for r in mine):
            source = f"camera size saved for every letter (bone-length check: {raw:.2f} -> {name})"
        elif known:
            source = f"camera size (bone-length check: {raw:.2f} -> {name})"
        else:
            source = f"estimated from bone lengths: {raw:.2f} -> {name} (the file saved no camera size)"
        for r in mine:
            r[5] = r[5] or known or value
        rows += mine
        person["rounds"].append({"round": rnd, "device": "phone" if device.get("mobile") else "computer",
                                 "camera": device.get("camera"), "aspect": round(mine[0][5], 4), "aspect_source": source})
        for letter, trials in d.get("motion", {}).items():
            for i, t in enumerate(trials):
                motion.append({"participant": code, "hand": hand, "round": rnd, "aspect": round(known or value, 4), "letter": letter,
                               "try": i + 1, "detected_live": t.get("detected"), "frames": t["frames"]})

    os.makedirs("data", exist_ok=True)
    with open(os.path.join("data", "landmarks.csv"), "w", newline="") as file:
        w = csv.writer(file)
        w.writerow(["participant", "hand", "experience", "round", "take", "aspect", "label"] + [f"{a}{i}" for i in range(21) for a in "xyz"])
        w.writerows([*r[:5], f"{r[5]:.4f}", r[6], *(f"{float(v):.5f}".rstrip("0").rstrip(".") for v in r[7:])] for r in rows)
    with open(os.path.join("data", "participants.json"), "w") as file:
        json.dump(participants, file, indent=1)
    with open(os.path.join("data", "motion.json"), "w") as file:
        json.dump(motion, file)

    print(f"{'code':10} {'hand':6} {'experience':11} {'rounds':>6} {'takes':>6} {'frames':>7}  camera shape")
    for code, info in participants.items():
        mine = [r for r in rows if r[0] == code]
        shapes = "; ".join(f"round {r['round']}: {r['aspect']:.2f} ({r['aspect_source']})" for r in info["rounds"])
        print(f"{code:10} {info['hand']:6} {info['experience']:11} {len(info['rounds']):>6} {len({r[4] for r in mine}):>6} {len(mine):>7}  {shapes}")
    print(f"\n{len(participants)} people, {len(rows)} frames -> data/landmarks.csv; {len(motion)} movement tries -> data/motion.json")


if __name__ == "__main__":
    main()
