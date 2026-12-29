import sys, threading
import cv2
import pyttsx3
from hand_detector import HandDetector, draw
from scoring import finger_angles, compare, load_signs
from speaker import speak

signs = load_signs()
if not signs:
    sys.exit("Record a sign first: python record_signs.py SIGN_NAME")
name = sys.argv[1] if len(sys.argv) > 1 else list(signs)[0]
if name not in signs:
    sys.exit(f"Unknown sign. Saved signs: {', '.join(signs)}")

engine = pyttsx3.init()
engine.setProperty("rate", 150)
_speaking = False
_lock = threading.Lock()


def speak(text):
    """Speak text in background thread; skips if already speaking."""
    global _speaking
    with _lock:
        if _speaking:
            return
        _speaking = True
    try:
        engine.say(text)
        engine.runAndWait()
    finally:
        with _lock:
            _speaking = False


detector, camera = HandDetector(), cv2.VideoCapture(0)
prev_text = ""
while True:
    ok, frame = camera.read()
    if not ok:
        break
    frame = cv2.flip(frame, 1)
    points, world = detector.detect(frame)
    text = "Show your hand"
    if points:
        draw(frame, points)
        score, tip = compare(finger_angles(world), signs[name])
        text = f"{name}: {score:.0f}  {tip}"
    cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    if text != prev_text:
        threading.Thread(target=speak, args=(text,), daemon=True).start()
        prev_text = text
    cv2.imshow("Sign Tutor (q to quit)", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break
camera.release()
cv2.destroyAllWindows()
