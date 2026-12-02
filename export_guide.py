"""Pick one typical example of each letter from data.csv and save it as docs/guide.json.

The website draws these as hand skeletons in the sign-language guide.
"Typical" = the sample closest to all the others of that letter (the medoid).
Each point is saved as [x, y, z]; z (depth) lets the page draw near fingers over far ones.
"""
import csv
import json
import numpy as np

hands = {}
with open("data.csv") as file:
    for row in csv.reader(file):
        points = np.array(row[1:], float).reshape(21, 3)
        points = points - points[0]
        biggest = np.abs(points[:, :2]).max()  # scale by the flat size; depth (z) is scaled the same way
        hands.setdefault(row[0], []).append(points / biggest if biggest else points)

guide = {}
for letter, examples in sorted(hands.items()):
    stack = np.array(examples)[:, :, :2].reshape(len(examples), -1)  # pick the typical one by shape (x, y)
    distances = ((stack[:, None, :] - stack[None, :, :]) ** 2).sum(-1).sum(1)
    typical = examples[int(distances.argmin())]
    guide[letter] = typical.round(3).tolist()

with open("docs/guide.json", "w") as file:
    json.dump(guide, file)
print("Saved docs/guide.json with", len(guide), "letters")
