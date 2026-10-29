from collections import defaultdict, deque

import cv2
import numpy as np

from vision.analysis.geometry import center

LABELS = {
    "person": "Personne",
    "car": "Voiture",
    "bus": "Bus",
    "bicycle": "Vélo",
    "motorcycle": "Moto",
    "all": "Toutes les classes",
}
KINDS = {
    "crossing": "Passage",
    "zone_enter": "Entrée",
    "zone_exit": "Sortie",
    "zone_dwell": "Séjour",
}


class Overlay:
    def __init__(self):
        self.history = defaultdict(lambda: deque(maxlen=60))

    def draw(self, image, points, rules, layers=None):
        layers = layers or {
            "boxes": True,
            "labels": True,
            "ids": True,
            "trails": True,
            "rules": True,
        }
        image = image.copy()
        for p in points:
            if p["state"] == "terminated":
                self.history.pop(p["track_id"], None)
                continue
            if p["state"] == "lost":
                continue
            box = p["bbox"]
            self.history[p["track_id"]].append(tuple(map(int, center(box))))
            color = (215, 210, 80) if p["state"] == "confirmed" else (170, 170, 170)
            if layers.get("trails") and len(self.history[p["track_id"]]) > 1:
                cv2.polylines(image, [np.asarray(self.history[p["track_id"]])], False, color, 2)
            x1, y1, x2, y2 = map(int, box)
            if layers.get("boxes"):
                cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
            text = []
            if layers.get("ids"):
                text.append(f"#{p['track_id']}")
            if layers.get("labels"):
                text.append(f"{p['label']} {p.get('confidence', 1):.0%}")
            if text:
                cv2.putText(
                    image,
                    "  ".join(text),
                    (max(0, x1), max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2,
                    cv2.LINE_AA,
                )
        if layers.get("rules"):
            for r in rules:
                if not r.enabled:
                    continue
                pts = np.asarray(r.points, dtype=np.int32)
                color = (160, 120, 255) if r.kind == "zone" else (50, 200, 255)
                if r.kind == "zone":
                    fill = image.copy()
                    cv2.fillPoly(fill, [pts], color)
                    image = cv2.addWeighted(image, 0.86, fill, 0.14, 0)
                    cv2.polylines(image, [pts], True, color, 2)
                else:
                    cv2.arrowedLine(image, tuple(pts[0]), tuple(pts[1]), color, 2, tipLength=0.04)
        return image
