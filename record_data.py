import csv
import time
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

options = vision.HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.3,
    min_hand_presence_confidence=0.3,
)
detector = vision.HandLandmarker.create_from_options(options)
camera = cv2.VideoCapture(0)
counts = {}
checked_size = False  # data.csv has no camera size: signmodel.OWNER_ASPECT assumes 640 x 480 (width / height = 4:3)
last_key = "none"

while True:
    success, frame = camera.read()
    if not success:
        break
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = detector.detect_for_video(image, int(time.monotonic() * 1000))

    height, width, _ = frame.shape
    if not checked_size:
        checked_size = True
        print(f"Camera picture: {width} x {height}")
        if abs(width / height - 4 / 3) > 0.01:
            print("!! This camera is not 4:3. Record into a new file, or the model will see your hands squashed (see signmodel.true_shape).")
    for hand in result.hand_landmarks:
        for point in hand:
            cv2.circle(frame, (int(point.x * width), int(point.y * height)), 5, (0, 255, 0), -1)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:  # 27 is the Esc key
        break
    if key != 255:  # 255 means "no key pressed"
        last_key = chr(key)
    if result.hand_landmarks and ord("a") <= key <= ord("z"):
        label = chr(key).upper()
        row = [label]
        for point in result.hand_landmarks[0]:
            row += [point.x, point.y, point.z]
        with open("data.csv", "a", newline="") as file:
            csv.writer(file).writerow(row)
        counts[label] = counts.get(label, 0) + 1

    cv2.putText(frame, f"Saved: {counts}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    hand_text = "Hand: YES" if result.hand_landmarks else "Hand: NO"
    cv2.putText(frame, f"{hand_text}   Last key: {last_key}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
    title = "Recorder - letter key = save, Esc = quit"
    cv2.imshow(title, frame)
    if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
        break  # the window was closed with the X button

camera.release()
cv2.destroyAllWindows()
