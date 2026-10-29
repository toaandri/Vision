import pytest

from vision.benchmark.metrics import summarize


def test_latency_units():
    summary = summarize([0.01, 0.02, 0.03])
    assert summary.frames == 3
    assert summary.mean_ms == pytest.approx(20)
    assert summary.processing_fps == pytest.approx(50)
    assert summary.p95_ms == pytest.approx(29)
