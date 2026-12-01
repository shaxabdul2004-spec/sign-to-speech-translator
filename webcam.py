import cv2

camera = cv2.VideoCapture(0)

while True:
    success, frame = camera.read()
    if not success:
        print("Could not read from the camera.")
        break

    frame = cv2.flip(frame, 1)
    cv2.imshow("My Webcam - press Q to quit", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
