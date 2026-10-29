from fractions import Fraction

import av
import numpy as np
import pytest

from vision.video.reader import VideoReader


def test_variable_intervals_and_exact_seek(tmp_path):
    source = tmp_path / "variable.mp4"
    times = [0, 0.1, 0.3, 0.35, 0.8]
    with av.open(str(source), "w") as output:
        stream = output.add_stream("libx264", rate=10)
        stream.width, stream.height, stream.pix_fmt = 64, 48, "yuv420p"
        stream.time_base = Fraction(1, 1000)
        stream.codec_context.time_base = Fraction(1, 1000)
        for t in times:
            frame = av.VideoFrame.from_ndarray(np.zeros((48, 64, 3), np.uint8), format="bgr24")
            frame.pts = round(t * 1000)
            frame.time_base = Fraction(1, 1000)
            for packet in stream.encode(frame):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)
    with VideoReader(str(source)) as reader:
        observed = []
        while (frame := reader.read()) is not None:
            observed.append(frame.timestamp)
        assert observed == pytest.approx(times, abs=0.02)
        reader.seek(3)
        frame = reader.read()
        assert frame.index == 3 and frame.timestamp == pytest.approx(0.35, abs=0.02)
    from vision.core.models import AnalysisConfig
    from vision.exports.bundle import export_annotated_video
    from vision.pipeline.engine import AnalysisEngine
    from vision.storage.repository import session_info
    from vision.storage.session import SessionStore
    from vision.tracking.tracker import MultiObjectTracker

    class EmptyDetector:
        def detect(self, frame):
            return []

    config = AnalysisConfig()
    database = tmp_path / "timestamps.sqlite3"
    store = SessionStore(database, str(source), config)
    engine = AnalysisEngine(EmptyDetector(), MultiObjectTracker(config))
    with VideoReader(str(source)) as reader:
        while (frame := reader.read()) is not None:
            store.append_result(engine.process(frame))
    store.close("completed")
    target = tmp_path / "export.mp4"
    export_annotated_video(database, session_info(database, store.id), target)
    with VideoReader(str(target)) as reader:
        observed = []
        while (frame := reader.read()) is not None:
            observed.append(frame.timestamp)
        assert observed == pytest.approx(times, abs=0.002)
