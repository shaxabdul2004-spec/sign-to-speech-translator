import cv2

FONT = cv2.FONT_HERSHEY_SIMPLEX
SMOOTH = cv2.LINE_AA
GREEN = (80, 220, 100)
YELLOW = (0, 215, 255)
WHITE = (255, 255, 255)

# Which of the 21 hand points are joined by a "bone"
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
         (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15),
         (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]


def draw_hand(frame, hand):
    height, width, _ = frame.shape
    points = [(int(p.x * width), int(p.y * height)) for p in hand]
    for start, end in BONES:
        cv2.line(frame, points[start], points[end], WHITE, 2, SMOOTH)
    for point in points:
        cv2.circle(frame, point, 4, GREEN, -1, SMOOTH)


def draw_hand_label(frame, hand, letter, hold):
    height, width, _ = frame.shape
    x = int(min(p.x for p in hand) * width)
    y = max(int(min(p.y for p in hand) * height) - 20, 140)
    color = GREEN if hold >= 1 else YELLOW
    cv2.putText(frame, letter or "?", (x, y), FONT, 1.2, color, 3, SMOOTH)
    cv2.rectangle(frame, (x, y + 8), (x + 60, y + 14), (70, 70, 70), -1)
    cv2.rectangle(frame, (x, y + 8), (x + int(60 * min(hold, 1.0)), y + 14), color, -1)
