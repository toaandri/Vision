import sqlite3

import cv2
import numpy as np
import pytest

from vision.core.models import AnalysisConfig, Detection
from vision.pipeline.engine import AnalysisEngine
from vision.storage.session import SessionStore
from vision.tracking.tracker import MultiObjectTracker
from vision.video.reader import VideoReader


@pytest.fixture
def video(tmp_path):
    path = tmp_path / "reference.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 25, (64, 48))
    assert writer.isOpened()
    for _ in range(8):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()
    return path


class FakeDetector:
    def detect(self, frame):
        x = frame.index
        return [Detection((x, 0, x + 20, 20), 0, "person", 0.9)]


def test_video_to_sqlite(video, tmp_path):
    config = AnalysisConfig(min_hits=1)
    engine = AnalysisEngine(FakeDetector(), MultiObjectTracker(config))
    database = tmp_path / "session.sqlite3"
    store = SessionStore(database, str(video), config)
    timestamps = []
    with VideoReader(str(video)) as reader:
        while (frame := reader.read()) is not None:
            timestamps.append(frame.timestamp)
            store.append(engine.process(frame).points)
    store.close("completed")
    assert len(timestamps) == 8
    assert all(b > a for a, b in zip(timestamps, timestamps[1:]))
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM points").fetchone()[0] == 8
        assert connection.execute("SELECT status FROM sessions").fetchone()[0] == "completed"


def test_corrupt_video(tmp_path):
    path = tmp_path / "corrupt.mp4"
    path.write_bytes(b"invalid-video")
    with pytest.raises(ValueError):
        VideoReader(str(path))


def test_seek(video):
    with VideoReader(str(video)) as reader:
        reader.seek(5)
        assert reader.read().index == 5


def test_worker_preview_and_stop(video, qtbot):
    from vision.ui.worker import VideoWorker

    worker = VideoWorker(str(video))
    try:
        with qtbot.waitSignal(worker.preview, timeout=5000) as signal:
            worker.start()
        assert signal.args[1] == 0
        assert not signal.args[0].isNull()
        with qtbot.waitSignal(worker.finished, timeout=5000):
            worker.stop_requested.set()
            worker.acknowledged.set()
    finally:
        worker.stop_requested.set()
        worker.acknowledged.set()
        worker.wait(5000)


def test_worker_reports_corrupt_file_without_crashing(tmp_path, qtbot):
    from vision.ui.worker import VideoWorker

    path = tmp_path / "corrupt.mp4"
    path.write_bytes(b"not-a-video")
    worker = VideoWorker(str(path))
    errors, statuses = [], []
    worker.error.connect(errors.append)
    worker.completed.connect(statuses.append)
    try:
        with qtbot.waitSignal(worker.finished, timeout=5000):
            worker.start()
        assert errors and statuses == ["failed"]
    finally:
        worker.stop_requested.set()
        worker.acknowledged.set()
        worker.wait(5000)
