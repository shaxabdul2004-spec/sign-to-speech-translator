"""Simple OpenCV-window version of the translator. For the friendly app, run app.py."""
import sys
import time
import cv2
from engine import SignTranslator
from ui import draw_panel

translator = SignTranslator()
camera = cv2.VideoCapture(0)
title = "Sign-to-Speech Translator"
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
    translator.process(frame)
    t = translator
    draw_panel(frame, " ".join(t.shown) or None, t.sure, t.hold, t.word, t.said, t.voice)

    if recorder:
        while frames_written < (time.monotonic() - start) * 20:  # keep real-time speed
            recorder.write(frame)
            frames_written += 1
    cv2.imshow(title, frame)
    key = cv2.waitKey(1) & 0xFF
    if key == 27:  # Esc
        break
    if key == 8:  # Backspace
        translator.delete_letter()
    if key == 9:  # Tab
        translator.next_voice()
    if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
        break

if recorder:
    recorder.release()
camera.release()
cv2.destroyAllWindows()
