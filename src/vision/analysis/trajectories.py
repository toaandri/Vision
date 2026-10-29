import json
import math

from vision.analysis.geometry import center
from vision.storage.repository import connection


def track_metrics(database, session_id):
    """Métriques visibles uniquement ; les prédictions perdues ne créent pas de distance."""
    current = None
    summary = None
    previous = None
    origin = None

    def finish():
        if summary is None:
            return None
        dx, dy = previous[0][0] - origin[0], previous[0][1] - origin[1]
        summary["dx_pixels"], summary["dy_pixels"] = dx, dy
        summary["direction_degrees"] = math.degrees(math.atan2(dy, dx))
        summary["mean_speed_pixels_per_second"] = (
            summary["distance_pixels"] / summary["visible_seconds"]
            if summary["visible_seconds"]
            else 0
        )
        return summary

    with connection(database) as conn:
        for row in conn.execute(
            "SELECT data FROM points WHERE session_id=? ORDER BY track_id,frame", (session_id,)
        ):
            p = json.loads(row[0])
            if p["track_id"] != current:
                if summary is not None:
                    yield finish()
                current, summary, previous, origin = p["track_id"], None, None, None
            if p["state"] in ("lost", "terminated"):
                if previous is not None:
                    previous = previous[0], previous[1], -2
                continue
            position = center(p["bbox"])
            if summary is None:
                origin = position
                summary = {
                    "track_id": current,
                    "label": p["label"],
                    "start_seconds": p["timestamp"],
                    "end_seconds": p["timestamp"],
                    "visible_seconds": 0.0,
                    "distance_pixels": 0.0,
                    "observed_frames": 0,
                }
            if previous is not None and p["frame"] == previous[2] + 1:
                summary["visible_seconds"] += p["timestamp"] - previous[1]
                summary["distance_pixels"] += math.dist(position, previous[0])
            summary["end_seconds"] = p["timestamp"]
            summary["observed_frames"] += 1
            previous = position, p["timestamp"], p["frame"]
        if summary is not None:
            yield finish()
