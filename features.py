import numpy as np


def normalize(numbers):
    points = np.array(numbers, dtype=float).reshape(21, 3)
    points = points - points[0]
    biggest = np.abs(points).max()
    if biggest > 0:
        points = points / biggest
    return points.flatten()
