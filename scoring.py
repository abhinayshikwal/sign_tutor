import json, os
import numpy as np

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signs.json")
FINGERS = {"thumb": (2, 3, 4), "index": (5, 6, 8), "middle": (9, 10, 12),
           "ring": (13, 14, 16), "little": (17, 18, 20)}


def angle(a, b, c):
    ba, bc = a - b, c - b
    cos = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-9)
    return float(np.degrees(np.arccos(np.clip(cos, -1, 1))))


def finger_angles(world_points):
    p = np.array([[q.x, q.y, q.z] for q in world_points])
    return [angle(p[a], p[b], p[c]) for a, b, c in FINGERS.values()]


def compare(live, target):
    diff = np.array(live) - np.array(target)
    score = max(0, 100 - np.abs(diff).mean() * 100 / 180)
    worst = int(np.argmax(np.abs(diff)))
    if abs(diff[worst]) < 20:
        return score, "Good job!"
    action = "Bend" if diff[worst] > 0 else "Straighten"
    return score, f"{action} your {list(FINGERS)[worst]} finger more"


def load_signs():
    if not os.path.exists(FILE):
        return {}
    with open(FILE) as f:
        return json.load(f)


def save_sign(name, angles):
    signs = load_signs()
    signs[name] = angles
    with open(FILE, "w") as f:
        json.dump(signs, f, indent=2)
