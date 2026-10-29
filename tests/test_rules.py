import pytest

from vision.analysis.geometry import iou
from vision.rules.line import LineCrossingRule


def test_iou():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0
    assert iou((0, 0, 0, 0), (0, 0, 0, 0)) == 0


def test_crossing_with_hysteresis():
    rule = LineCrossingRule((0, 0), (100, 0), hysteresis=3)
    assert rule.update(1, (50, -10)) is None
    for y in (-2, 1, -1, 2):
        assert rule.update(1, (50, y)) is None
    assert rule.update(1, (50, 10)) == "negative_to_positive"
    assert rule.update(1, (50, 11)) is None


def test_crossing_outside_segment():
    rule = LineCrossingRule((0, 0), (100, 0))
    rule.update(1, (150, -10))
    assert rule.update(1, (150, 10)) is None


def test_invalid_line():
    with pytest.raises(ValueError):
        LineCrossingRule((0, 0), (0, 0))
