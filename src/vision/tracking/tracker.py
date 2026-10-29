from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.optimize import linear_sum_assignment

from vision.analysis.geometry import iou
from vision.core.models import AnalysisConfig, Detection, TrackPoint, TrackState


@dataclass
class _Track:
    id: int
    detection: Detection
    x: np.ndarray
    covariance: np.ndarray
    hits: int = 1
    missed: int = 0

    @property
    def bbox(self):
        return tuple(float(v) for v in self.x[:4])


class MultiObjectTracker:
    """État [x1,y1,x2,y2,vx1,vy1,vx2,vy2], vitesse en pixels/seconde."""

    def __init__(self, config: AnalysisConfig):
        self.config = config
        self.tracks: list[_Track] = []
        self.next_id = 1
        self.last_timestamp: float | None = None

    def update(self, detections: list[Detection], frame: int, timestamp: float):
        if not isfinite(timestamp) or (
            self.last_timestamp is not None and timestamp <= self.last_timestamp
        ):
            raise ValueError("Le tracker exige des timestamps strictement croissants.")
        dt = timestamp - self.last_timestamp if self.last_timestamp is not None else 0
        self.last_timestamp = timestamp
        transition = np.eye(8)
        transition[:4, 4:] = np.eye(4) * dt
        observation = np.zeros((4, 8))
        observation[:, :4] = np.eye(4)
        for track in self.tracks:
            track.x = transition @ track.x
            track.covariance = transition @ track.covariance @ transition.T + np.eye(8)
            track.missed += 1

        costs = np.full((len(self.tracks), len(detections)), 1e6)
        for row, track in enumerate(self.tracks):
            for col, detection in enumerate(detections):
                overlap = iou(track.bbox, detection.bbox)
                if (
                    track.detection.class_id == detection.class_id
                    and overlap >= self.config.association_iou
                ):
                    costs[row, col] = 1 - overlap
        matched = set()
        if costs.size:
            rows, cols = linear_sum_assignment(costs)
            for row, col in zip(rows, cols):
                if costs[row, col] >= 1e6:
                    continue
                track = self.tracks[row]
                detection = detections[col]
                innovation = np.asarray(detection.bbox) - observation @ track.x
                residual = observation @ track.covariance @ observation.T + np.eye(4) * 4
                gain = np.linalg.solve(residual, observation @ track.covariance).T
                track.x += gain @ innovation
                correction = np.eye(8) - gain @ observation
                track.covariance = (
                    correction @ track.covariance @ correction.T + gain @ (np.eye(4) * 4) @ gain.T
                )
                track.detection = detection
                track.hits += 1
                track.missed = 0
                matched.add(col)
        for col, detection in enumerate(detections):
            if col not in matched:
                self.tracks.append(
                    _Track(
                        self.next_id,
                        detection,
                        np.array([*detection.bbox, 0, 0, 0, 0], dtype=float),
                        np.eye(8) * 100,
                    )
                )
                self.next_id += 1
        points = []
        survivors = []
        for track in self.tracks:
            if track.missed > self.config.max_age:
                state = TrackState.TERMINATED
            elif track.missed:
                state = TrackState.LOST
            elif track.hits >= self.config.min_hits:
                state = TrackState.CONFIRMED
            else:
                state = TrackState.TENTATIVE
            points.append(
                TrackPoint(
                    track.id,
                    frame,
                    timestamp,
                    track.bbox,
                    track.detection.label,
                    state,
                    track.detection.confidence,
                    track.detection.class_id,
                )
            )
            if state != TrackState.TERMINATED:
                survivors.append(track)
        self.tracks = survivors
        return points
