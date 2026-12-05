"""Combine volunteers' files from contribute.html into one dataset.

1. Put every signspeak-data-*.txt (or .json) file you receive into the folder  contributions/
2. Run:  .venv\\Scripts\\python.exe import_contributions.py

It writes
- dataset_all.csv   one row per hand sample: participant, hand, experience, label, 63 numbers
                    (your own original recordings in data.csv are included as participant "P-OWNER")
- motion_all.json   the J and Z movement tries, with whether the app's movement rules caught them
and prints a summary per person, so you can spot empty or broken files.
"""
import csv
import glob
import json
import os
from collections import Counter

OWNER = "P-OWNER"
rows, motion, people = [], [], []

# the original recordings (one signer: the project owner)
with open("data.csv") as file:
    for r in csv.reader(file):
        if r:
            rows.append([OWNER, "right", "learning", r[0], *r[1:]])
people.append((OWNER, "right", "learning", Counter(r[3] for r in rows), 0, 0))

for path in sorted(glob.glob(os.path.join("contributions", "*.json")) + glob.glob(os.path.join("contributions", "*.txt"))):
    try:
        d = json.load(open(path, encoding="utf-8"))
        p = d["participant"]
        code, hand, exp = p["code"], p.get("hand", "?"), p.get("experience", "?")
    except (OSError, ValueError, KeyError) as err:
        print(f"!! skipped {path}: not a SignSpeak data file ({err})")
        continue
    if code in {x[0] for x in people}:
        print(f"!! skipped {path}: code {code} was already imported")
        continue
    counts = Counter()
    for letter, samples in d.get("static", {}).items():
        for s in samples:
            if len(s) == 64:  # label + 21 points × (x, y, z)
                rows.append([code, hand, exp, *s])
                counts[letter] += 1
    caught = tries = 0
    for letter, trials in d.get("motion", {}).items():
        for i, t in enumerate(trials):
            motion.append({"participant": code, "hand": hand, "letter": letter, "try": i + 1, "detected": t.get("detected"), "frames": t["frames"]})
            tries += 1
            caught += t.get("detected") == letter
    people.append((code, hand, exp, counts, caught, tries))

with open("dataset_all.csv", "w", newline="") as file:
    csv.writer(file).writerows(rows)
with open("motion_all.json", "w") as file:
    json.dump(motion, file)

print(f"{'code':10} {'hand':6} {'experience':11} {'letters':>7} {'samples':>8}  J/Z caught")
for code, hand, exp, counts, caught, tries in people:
    jz = f"{caught}/{tries}" if tries else "-"
    print(f"{code:10} {hand:6} {exp:11} {len(counts):>7} {sum(counts.values()):>8}  {jz}")
print(f"\n{len(people)} people, {len(rows)} hand samples -> dataset_all.csv; {len(motion)} movement tries -> motion_all.json")
