import logging
import platform
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from queue import Empty, Queue
from threading import Event

import cv2
import psutil
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from vision.core.fingerprint import fingerprint
from vision.core.models import AnalysisConfig, TrackState
from vision.core.paths import DATABASE
from vision.detection.yolo import YoloDetector
from vision.pipeline.engine import AnalysisEngine
from vision.storage.repository import frame_points
from vision.storage.session import SessionStore
from vision.tracking.baseline import IoUTracker
from vision.tracking.tracker import MultiObjectTracker
from vision.video.reader import VideoReader


class VideoWorker(QThread):
    preview = Signal(QImage, int, float, float)
    metadata = Signal(int, int, float, int)
    info = Signal(object)
    packet = Signal(object)
    error = Signal(str)
    completed = Signal(str)
    session_created = Signal(str)

    def __init__(
        self,
        source: str,
        config: AnalysisConfig | None = None,
        rules=None,
        database=None,
        playback_session=None,
        detector_factory=None,
    ):
        super().__init__()
        self.source, self.config = source, config
        self.rules = [r.model_copy(deep=True) for r in (rules or [])]
        self.database = Path(database or DATABASE)
        self.playback_session = playback_session
        self.detector_factory = detector_factory or YoloDetector
        self.stop_requested, self.paused, self.acknowledged = Event(), Event(), Event()
        self.commands: Queue[int] = Queue(maxsize=1)
        if config is None:
            self.paused.set()

    def seek(self, index: int):
        if self.config is not None:
            return
        try:
            self.commands.get_nowait()
        except Empty:
            pass
        self.commands.put_nowait(index)

    def run(self):
        store = None
        status = "failed"
        details = {}
        started = time.perf_counter()
        peak_memory = 0
        counts = Counter()
        classes = Counter()
        seen_tracks = set()
        try:
            engine = None
            if self.config is not None:
                tracker = (
                    MultiObjectTracker(self.config)
                    if self.config.tracker == "kalman"
                    else IoUTracker(self.config)
                )
                engine = AnalysisEngine(self.detector_factory(self.config), tracker, self.rules)
                self.database.parent.mkdir(parents=True, exist_ok=True)
                store = SessionStore(self.database, self.source, self.config)
                self.session_created.emit(store.id)
            with VideoReader(self.source) as reader:
                meta = {
                    "width": reader.width,
                    "height": reader.height,
                    "fps": reader.fps,
                    "count": reader.count,
                    "duration": reader.duration,
                    "codec": reader.codec,
                }
                self.metadata.emit(reader.width, reader.height, reader.fps, reader.count)
                self.info.emit(meta)
                details = {
                    "video": meta,
                    "rules": [r.model_dump() for r in self.rules],
                    "machine": {
                        "system": platform.platform(),
                        "python": platform.python_version(),
                        "processor": platform.processor(),
                    },
                    "model_sha256": "",
                }
                if store:
                    model = Path(self.config.model_path)
                    if model.is_file():
                        details["model_sha256"] = fingerprint(model, self.stop_requested)
                    details["source_sha256"] = fingerprint(Path(self.source), self.stop_requested)
                    store.set_details(details)
                first = True
                while not self.stop_requested.is_set():
                    repositioned = False
                    try:
                        reader.seek(self.commands.get_nowait(), self.stop_requested)
                        repositioned = True
                    except Empty:
                        pass
                    if self.stop_requested.is_set():
                        break
                    if self.paused.is_set() and not first and not repositioned:
                        self.stop_requested.wait(0.03)
                        continue
                    first = False
                    frame_started = time.perf_counter()
                    frame = reader.read()
                    if frame is None:
                        if engine:
                            status = "completed"
                            break
                        self.paused.set()
                        continue
                    points, events, fps = [], [], 0.0
                    if engine:
                        result = engine.process(frame)
                        store.append_result(result)
                        points = [asdict(p) for p in result.points]
                        events = [asdict(e) for e in result.events]
                        fps = 1 / max(result.latency_seconds, 1e-9)
                        for p in result.points:
                            if p.state == TrackState.CONFIRMED and p.track_id not in seen_tracks:
                                seen_tracks.add(p.track_id)
                                classes[p.label] += 1
                        for e in result.events:
                            counts[e.kind] += 1
                    elif self.playback_session:
                        points = frame_points(self.database, self.playback_session, frame.index)
                    peak_memory = max(peak_memory, psutil.Process().memory_info().rss)
                    rgb = cv2.cvtColor(frame.image, cv2.COLOR_BGR2RGB)
                    image = QImage(
                        rgb.data,
                        rgb.shape[1],
                        rgb.shape[0],
                        rgb.strides[0],
                        QImage.Format.Format_RGB888,
                    ).copy()
                    self.acknowledged.clear()
                    self.preview.emit(image, frame.index, frame.timestamp, fps)
                    self.packet.emit(
                        {
                            "image": image,
                            "frame": frame.index,
                            "timestamp": frame.timestamp,
                            "points": points,
                            "events": events,
                            "fps": fps,
                            "counts": dict(counts),
                            "classes": dict(classes),
                            "tracks": len(seen_tracks),
                            "active": sum(p["state"] == "confirmed" for p in points),
                            "memory_mb": peak_memory / 1024**2,
                        }
                    )
                    while not self.acknowledged.wait(0.03):
                        if self.stop_requested.is_set():
                            break
                    if engine is None:
                        next_delay = max(0, 1 / reader.fps - (time.perf_counter() - frame_started))
                        self.stop_requested.wait(next_delay)
                if self.stop_requested.is_set():
                    status = "cancelled"
        except InterruptedError as exc:
            status = "cancelled"
            if not self.stop_requested.is_set():
                self.error.emit(str(exc))
        except Exception as exc:
            logging.getLogger("vision.worker").exception("Traitement interrompu")
            self.error.emit(str(exc))
        finally:
            if store:
                try:
                    details["wall_seconds"] = time.perf_counter() - started
                    details["peak_memory_mb"] = peak_memory / 1024**2
                    details["classes"] = dict(classes)
                    details["counts"] = dict(counts)
                    store.set_details(details)
                    store.close(status)
                except Exception as exc:
                    status = "failed"
                    self.error.emit(f"Erreur de sauvegarde : {exc}")
            self.completed.emit(status)
