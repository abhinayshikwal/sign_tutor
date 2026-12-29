import sys
import cv2
import numpy as np
from hand_detector import HandDetector, draw
from scoring import finger_angles, save_sign

if len(sys.argv) < 2:
    sys.exit("Use: python record_signs.py SIGN_NAME")
name, samples = sys.argv[1], []
detector, camera = HandDetector(), cv2.VideoCapture(0)
while len(samples) < 10:
    ok, frame = camera.read()
    if not ok:
        break
    frame = cv2.flip(frame, 1)
    points, world = detector.detect(frame)
    if points:
        draw(frame, points)
    cv2.putText(frame, f"{name}: press s to save ({len(samples)}/10), q to quit",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    cv2.imshow("Record", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord("s") and world:
        samples.append(finger_angles(world))
    elif key == ord("q"):
        break
camera.release()
cv2.destroyAllWindows()
if samples:
    save_sign(name, np.mean(samples, axis=0).tolist())
    print("Saved", name)
