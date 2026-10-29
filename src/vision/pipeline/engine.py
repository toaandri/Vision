from dataclasses import dataclass
from time import perf_counter

from vision.core.models import Detection, EventRecord, Frame, SpatialRule, TrackPoint
from vision.detection.base import Detector
from vision.rules.engine import RuleEngine
from vision.tracking.tracker import MultiObjectTracker


@dataclass(frozen=True)
class AnalysisResult:
    frame: Frame
    points: list[TrackPoint]
    latency_seconds: float
    detections: list[Detection]
    events: list[EventRecord]


class AnalysisEngine:
    def __init__(
        self,
        detector: Detector,
        tracker: MultiObjectTracker,
        rules: list[SpatialRule] | None = None,
    ):
        self.detector = detector
        self.tracker = tracker
        self.rules = RuleEngine(rules or [])

    def process(self, frame: Frame) -> AnalysisResult:
        start = perf_counter()
        detections = self.detector.detect(frame)
        points = self.tracker.update(detections, frame.index, frame.timestamp)
        events = self.rules.process(points)
        return AnalysisResult(frame, points, perf_counter() - start, detections, events)
