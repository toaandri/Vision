import pytest

from vision.core.models import AnalysisConfig, Detection, TrackState
from vision.tracking.tracker import MultiObjectTracker


def detection(x=0, class_id=0):
    return Detection((x, 0, x + 20, 20), class_id, "person", 0.9)


def test_stable_track_and_short_occlusion():
    tracker = MultiObjectTracker(AnalysisConfig(min_hits=2, max_age=2))
    first = tracker.update([detection()], 0, 0)[0]
    confirmed = tracker.update([detection(1)], 1, 0.04)[0]
    assert confirmed.track_id == first.track_id
    assert confirmed.state == TrackState.CONFIRMED
    assert tracker.update([], 2, 0.08)[0].state == TrackState.LOST
    recovered = tracker.update([detection(3)], 3, 0.12)[0]
    assert recovered.track_id == first.track_id
    assert recovered.state == TrackState.CONFIRMED


def test_termination_and_ids_never_reused():
    tracker = MultiObjectTracker(AnalysisConfig(max_age=0, min_hits=1))
    first = tracker.update([detection()], 0, 0)[0]
    assert tracker.update([], 1, 1)[0].state == TrackState.TERMINATED
    assert tracker.update([detection()], 2, 2)[0].track_id > first.track_id


def test_classes_do_not_associate():
    tracker = MultiObjectTracker(AnalysisConfig())
    tracker.update([detection()], 0, 0)
    points = tracker.update([detection(class_id=2)], 1, 1)
    assert {point.track_id for point in points} == {1, 2}


def test_invalid_timestamp():
    tracker = MultiObjectTracker(AnalysisConfig())
    tracker.update([], 0, 1)
    with pytest.raises(ValueError):
        tracker.update([], 1, 1)
