import csv
import json

import av
import numpy as np
import pytest

from vision.benchmark.compare import compare_sessions
from vision.core.models import AnalysisConfig, Detection, SpatialRule, TrackPoint, TrackState
from vision.exports.bundle import export_bundle
from vision.pipeline.engine import AnalysisEngine
from vision.rules.engine import RuleEngine
from vision.storage.repository import iter_rows, session_info
from vision.storage.session import SessionStore
from vision.tracking.baseline import IoUTracker
from vision.tracking.tracker import MultiObjectTracker
from vision.video.reader import VideoReader


def point(x, y, t, state=TrackState.CONFIRMED):
    return TrackPoint(1, int(t * 10), t, (x - 5, y - 5, x + 5, y + 5), "car", state)


def test_line_direction_filter_and_cooldown():
    rule = SpatialRule(
        name="Ligne",
        kind="line",
        points=[(0, 50), (100, 50)],
        direction="negative_to_positive",
        hysteresis=2,
        cooldown=1,
    )
    engine = RuleEngine([rule])
    assert engine.process([point(50, 40, 0)]) == []
    event = engine.process([point(50, 60, 0.1)])
    assert len(event) == 1 and event[0].direction == "negative_to_positive"
    assert engine.process([point(50, 40, 0.2)]) == []
    assert engine.process([point(50, 60, 0.3)]) == []


def test_zone_enter_dwell_exit_once_and_loss_does_not_add_time():
    rule = SpatialRule(
        name="Zone",
        kind="zone",
        points=[(20, 20), (100, 20), (100, 100), (20, 100)],
        dwell_seconds=1,
        hysteresis=2,
    )
    engine = RuleEngine([rule])
    assert [e.kind for e in engine.process([point(50, 50, 0)])] == ["zone_enter"]
    assert engine.process([point(50, 50, 0.5)]) == []
    assert engine.process([point(50, 50, 1, TrackState.LOST)]) == []
    assert engine.process([point(50, 50, 10)]) == []
    dwell = engine.process([point(50, 50, 10.6)])
    assert [e.kind for e in dwell] == ["zone_dwell"]
    assert dwell[0].duration == pytest.approx(1.1)
    assert engine.process([point(50, 50, 11)]) == []
    assert [e.kind for e in engine.process([point(110, 50, 12)])] == ["zone_exit"]
    assert [e.kind for e in engine.process([point(50, 50, 13)])] == ["zone_enter"]


def test_disabled_and_target_rules():
    engine = RuleEngine(
        [
            SpatialRule(
                name="Zone", kind="zone", points=[(0, 0), (100, 0), (100, 100)], target="person"
            ),
            SpatialRule(name="Inactive", kind="line", points=[(0, 50), (100, 50)], enabled=False),
        ]
    )
    assert engine.process([point(50, 20, 0)]) == []
    assert engine.process([point(50, 80, 1)]) == []


def test_terminated_track_frees_rule_state():
    engine = RuleEngine(
        [SpatialRule(name="Zone", kind="zone", points=[(0, 0), (100, 0), (100, 100), (0, 100)])]
    )
    engine.process([point(50, 50, 0)])
    engine.process([point(50, 50, 1, TrackState.TERMINATED)])
    assert not engine.zones


class ReferenceDetector:
    def detect(self, frame):
        x = 10 + frame.index * 3
        return [Detection((x, 20, x + 20, 40), 2, "car", 0.95)]


@pytest.fixture
def analyzed(tmp_path):
    source = tmp_path / "source.mp4"
    with av.open(str(source), "w") as output:
        stream = output.add_stream("libx264", rate=10)
        stream.width, stream.height, stream.pix_fmt = 120, 80, "yuv420p"
        for _ in range(25):
            frame = av.VideoFrame.from_ndarray(
                np.zeros((80, 120, 3), dtype=np.uint8), format="bgr24"
            )
            for packet in stream.encode(frame):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)
    rules = [
        SpatialRule(name="Passages", kind="line", points=[(55, 0), (55, 80)]),
        SpatialRule(
            name="Présence",
            kind="zone",
            points=[(30, 10), (80, 10), (80, 60), (30, 60)],
            dwell_seconds=0.4,
        ),
    ]
    database = tmp_path / "analysis.sqlite3"
    ids = []
    for method, tracker_class in [("kalman", MultiObjectTracker), ("iou", IoUTracker)]:
        config = AnalysisConfig(min_hits=1, tracker=method)
        store = SessionStore(database, str(source), config)
        store.set_details({"rules": [r.model_dump() for r in rules], "peak_memory_mb": 100})
        engine = AnalysisEngine(ReferenceDetector(), tracker_class(config), rules)
        with VideoReader(str(source)) as reader:
            while (frame := reader.read()) is not None:
                store.append_result(engine.process(frame))
        store.close("completed")
        ids.append(store.id)
    return database, ids, source


def test_complete_export_csv_json_pdf_and_h264(analyzed, tmp_path):
    database, ids, source = analyzed
    folder = export_bundle(database, ids[0], tmp_path / "export", video=True)
    assert not (folder / "INCOMPLET.txt").exists()
    events = list(csv.DictReader((folder / "evenements.csv").open(encoding="utf-8-sig")))
    data = json.loads((folder / "resultats.json").read_text(encoding="utf-8"))
    assert len(events) == len(data["events"]) == 4
    assert {e["kind"] for e in data["events"]} == {
        "crossing",
        "zone_enter",
        "zone_dwell",
        "zone_exit",
    }
    assert len(data["frames"]) == 25
    assert (folder / "rapport.pdf").read_bytes().startswith(b"%PDF")
    with VideoReader(str(folder / "video-annotee.mp4")) as reader:
        frames = []
        while (frame := reader.read()) is not None:
            frames.append(frame)
        assert len(frames) == 25
        assert frames[-1].timestamp == pytest.approx(2.4, abs=0.01)


def test_comparison_and_count_error(analyzed):
    database, ids, _ = analyzed
    rows = compare_sessions(database, ids, expected_count=1)
    assert [r["counted"] for r in rows] == [1, 1]
    assert all(r["absolute_error"] == 0 for r in rows)


def test_disk_error_keeps_incomplete_marker(analyzed, tmp_path, monkeypatch):
    database, ids, _ = analyzed

    def broken(*args):
        raise OSError("disque plein")

    monkeypatch.setattr("vision.exports.bundle.create_report", broken)
    folder = tmp_path / "broken"
    with pytest.raises(OSError):
        export_bundle(database, ids[0], folder)
    assert "disque plein" in (folder / "INCOMPLET.txt").read_text(encoding="utf-8")


def test_compare_rejects_partial_session(analyzed):
    database, ids, _ = analyzed
    import sqlite3

    with sqlite3.connect(database) as conn:
        conn.execute("UPDATE sessions SET status='cancelled' WHERE id=?", (ids[1],))
    with pytest.raises(ValueError):
        compare_sessions(database, ids)


def test_french_event_filters_and_motion_metrics(analyzed):
    from vision.analysis.trajectories import track_metrics
    from vision.storage.repository import event_page

    database, ids, _ = analyzed
    assert len(event_page(database, ids[0], search="Voiture")) == 4
    assert len(event_page(database, ids[0], search="Passage")) == 1
    assert len(event_page(database, ids[0], search="Séjour")) == 1
    metrics = list(track_metrics(database, ids[0]))
    assert len(metrics) == 1
    assert metrics[0]["visible_seconds"] > 2
    assert metrics[0]["distance_pixels"] > 50


def test_invalid_rule_geometry():
    with pytest.raises(ValueError):
        SpatialRule(name="Vide", kind="line", points=[(0, 0), (0, 0)])
    with pytest.raises(ValueError):
        SpatialRule(name="Plate", kind="zone", points=[(0, 0), (1, 1), (2, 2)])
    with pytest.raises(ValueError):
        SpatialRule(name="Invalide", kind="line", points=[(0, 0), (float("nan"), 10)])


def test_worker_full_analysis_is_persisted(tmp_path, qtbot):
    from vision.ui.worker import VideoWorker

    source = tmp_path / "worker.mp4"
    with av.open(str(source), "w") as output:
        stream = output.add_stream("libx264", rate=10)
        stream.width, stream.height, stream.pix_fmt = 120, 80, "yuv420p"
        for _ in range(20):
            for packet in stream.encode(
                av.VideoFrame.from_ndarray(np.zeros((80, 120, 3), np.uint8), format="bgr24")
            ):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)
    database = tmp_path / "worker.sqlite3"
    rule = SpatialRule(name="Ligne", kind="line", points=[(45, 0), (45, 80)])
    worker = VideoWorker(
        str(source),
        AnalysisConfig(min_hits=1),
        [rule],
        database=database,
        detector_factory=lambda _: ReferenceDetector(),
    )
    ids, errors = [], []
    worker.packet.connect(lambda _: worker.acknowledged.set())
    worker.session_created.connect(ids.append)
    worker.error.connect(errors.append)
    try:
        with qtbot.waitSignal(worker.finished, timeout=15000):
            worker.start()
        assert not errors
        info = session_info(database, ids[0])
        assert info["status"] == "completed" and info["metrics"]["frames"] == 20
        assert info["details"]["source_sha256"]
        assert len(list(iter_rows(database, ids[0], "events"))) == 1
    finally:
        worker.stop_requested.set()
        worker.acknowledged.set()
        worker.wait(5000)
