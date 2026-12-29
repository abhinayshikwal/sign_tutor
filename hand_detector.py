import os, time, urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")
URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
       "hand_landmarker/float16/latest/hand_landmarker.task")


class HandDetector:
    def __init__(self):
        if not os.path.exists(MODEL):
            urllib.request.urlretrieve(URL, MODEL)
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=MODEL),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1)
        self.model = vision.HandLandmarker.create_from_options(options)
        self.last_ms = 0

    def detect(self, frame):
        """Return (screen_points, world_points), or (None, None) if no hand."""
        h, w = frame.shape[:2]
        small = cv2.resize(frame, (480, int(480 * h / w)))  # smaller = faster
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        self.last_ms = max(self.last_ms + 1, int(time.monotonic() * 1000))
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.model.detect_for_video(image, self.last_ms)
        if not result.hand_landmarks:
            return None, None
        return result.hand_landmarks[0], result.hand_world_landmarks[0]


def draw(frame, points):
    h, w = frame.shape[:2]
    for p in points:
        cv2.circle(frame, (int(p.x * w), int(p.y * h)), 4, (0, 255, 0), -1)
