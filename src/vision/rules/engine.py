from uuid import uuid4

import cv2
import numpy as np

from vision.analysis.geometry import center
from vision.core.models import EventRecord, SpatialRule, TrackState
from vision.rules.line import LineCrossingRule


class RuleEngine:
    def __init__(self, rules: list[SpatialRule]):
        if len({r.id for r in rules}) != len(rules):
            raise ValueError("Les identifiants des règles doivent être uniques.")
        self.rules = [rule for rule in rules if rule.enabled]
        self.lines = {
            r.id: LineCrossingRule(r.points[0], r.points[1], hysteresis=r.hysteresis)
            for r in self.rules
            if r.kind == "line"
        }
        self.zones: dict[tuple[str, int], dict] = {}
        self.last_crossing: dict[tuple[str, int], float] = {}

    def process(self, points) -> list[EventRecord]:
        events = []
        for point in points:
            for rule in self.rules:
                key = rule.id, point.track_id
                if point.state == TrackState.TERMINATED:
                    self.zones.pop(key, None)
                    self.last_crossing.pop(key, None)
                    if rule.id in self.lines:
                        self.lines[rule.id].forget(point.track_id)
                    continue
                if point.state == TrackState.LOST:
                    if key in self.zones:
                        self.zones[key]["last"] = None
                    continue
                if point.state != TrackState.CONFIRMED:
                    continue
                if rule.target != "all" and rule.target != point.label:
                    continue

                def emit(kind, direction="", duration=0.0):
                    events.append(
                        EventRecord(
                            str(uuid4()),
                            rule.id,
                            rule.name,
                            point.track_id,
                            point.label,
                            point.timestamp,
                            point.frame,
                            kind,
                            direction,
                            duration,
                        )
                    )

                position = center(point.bbox)
                if rule.kind == "line":
                    direction = self.lines[rule.id].update(point.track_id, position)
                    if direction and rule.direction in ("both", direction):
                        if point.timestamp - self.last_crossing.get(key, -1e9) >= rule.cooldown:
                            emit("crossing", direction)
                            self.last_crossing[key] = point.timestamp
                else:
                    polygon = np.asarray(rule.points, dtype=np.float32)
                    distance = cv2.pointPolygonTest(polygon, position, True)
                    state = self.zones.get(key)
                    # Hystérésis : conserver l'état à proximité de la frontière.
                    inside = distance >= 0 if state is None else distance >= -rule.hysteresis
                    if state is None and inside:
                        state = {"last": point.timestamp, "duration": 0.0, "emitted": False}
                        self.zones[key] = state
                        emit("zone_enter")
                    elif state is not None and not inside:
                        emit("zone_exit", duration=state["duration"])
                        self.zones.pop(key)
                        state = None
                    elif state is not None:
                        if state["last"] is not None:
                            state["duration"] += point.timestamp - state["last"]
                        state["last"] = point.timestamp
                    if state and not state["emitted"] and state["duration"] >= rule.dwell_seconds:
                        emit("zone_dwell", duration=state["duration"])
                        state["emitted"] = True
        return events
