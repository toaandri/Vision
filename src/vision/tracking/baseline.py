from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

from vision.analysis.geometry import iou
from vision.core.models import AnalysisConfig, Detection, TrackPoint, TrackState


@dataclass
class _Entry:
    id: int
    detection: Detection
    hits: int = 1
    missed: int = 0


class IoUTracker:
    """Baseline sans prédiction pour comparer le bénéfice du Kalman."""

    def __init__(self, config: AnalysisConfig):
        self.config = config
        self.tracks: list[_Entry] = []
        self.next_id = 1

    def update(self, detections, frame, timestamp):
        cost = np.full((len(self.tracks), len(detections)), 1e6)
        for i, track in enumerate(self.tracks):
            track.missed += 1
            for j, detection in enumerate(detections):
                overlap = iou(track.detection.bbox, detection.bbox)
                if (
                    detection.class_id == track.detection.class_id
                    and overlap >= self.config.association_iou
                ):
                    cost[i, j] = 1 - overlap
        matched = set()
        if cost.size:
            rows, cols = linear_sum_assignment(cost)
            for i, j in zip(rows, cols):
                if cost[i, j] < 1e6:
                    track = self.tracks[i]
                    track.detection, track.missed = detections[j], 0
                    track.hits += 1
                    matched.add(j)
        for j, detection in enumerate(detections):
            if j not in matched:
                self.tracks.append(_Entry(self.next_id, detection))
                self.next_id += 1
        result = []
        alive = []
        for track in self.tracks:
            state = (
                TrackState.TERMINATED
                if track.missed > self.config.max_age
                else TrackState.LOST
                if track.missed
                else TrackState.CONFIRMED
                if track.hits >= self.config.min_hits
                else TrackState.TENTATIVE
            )
            d = track.detection
            result.append(
                TrackPoint(
                    track.id, frame, timestamp, d.bbox, d.label, state, d.confidence, d.class_id
                )
            )
            if state != TrackState.TERMINATED:
                alive.append(track)
        self.tracks = alive
        return result
