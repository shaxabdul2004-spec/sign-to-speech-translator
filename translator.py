import pickle
import sys
import time
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from features import normalize
from speech import say

with open("model.pkl", "rb") as file:
    model = pickle.load(file)

options = vision.HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.3,
    min_hand_presence_confidence=0.3,
)
detector = vision.HandLandmarker.create_from_options(options)
camera = cv2.VideoCapture(0)
title = "Translator - press Esc to quit"
last_letter = None
same_count = 0
word = ""
said = ""
last_added = None
no_hand_count = 0
recorder = None
if "--record" in sys.argv:  # save a demo video while running
    size = (int(camera.get(cv2.CAP_PROP_FRAME_WIDTH)), int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    recorder = cv2.VideoWriter("demo.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 20, size)
    start = time.monotonic()
    frames_written = 0

while True:
    success, frame = camera.read()
    if not success:
        break
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = detector.detect_for_video(image, int(time.monotonic() * 1000))

    text = "Show a sign..."
    letter = None
    if result.hand_landmarks:
        numbers = []
        for point in result.hand_landmarks[0]:
            numbers += [point.x, point.y, point.z]
        chances = model.predict_proba([normalize(numbers)])[0]
        best = chances.argmax()
        if chances[best] > 0.7:
            letter = model.classes_[best]
            text = f"{letter}  ({chances[best]:.0%} sure)"
        else:
            text = "Not sure..."

    if letter == last_letter:
        same_count += 1
    else:
        same_count = 0
        last_letter = letter
    if letter and same_count == 15 and letter != last_added:
        word += letter
        last_added = letter
        print("Translator: asking to say", letter, flush=True)
        say(letter)

    if result.hand_landmarks:
        no_hand_count = 0
    else:
        no_hand_count += 1
    if no_hand_count == 8:  # hand lowered briefly: the same letter is allowed again
        last_added = None
    if no_hand_count == 45 and word:  # hand away longer: the word is finished
        said = word.lower()
        print("Translator: asking to say word", said, flush=True)
        say(said)
        word = ""

    cv2.putText(frame, text, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
    cv2.putText(frame, f"Word: {word}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 2)
    cv2.putText(frame, f"Said: {said}", (10, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    if recorder:
        while frames_written < (time.monotonic() - start) * 20:  # keep real-time speed
            recorder.write(frame)
            frames_written += 1
    cv2.imshow(title, frame)
    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break
    if key == 8:  # 8 is the Backspace key
        word = word[:-1]
        last_added = None
    if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
        break

if recorder:
    recorder.release()
camera.release()
cv2.destroyAllWindows()
