"""Recette reproductible sur une séquence créée localement, sans vidéo privée.

Les détections de référence sont fournies pour tester le suivi et les comptages.
Ce scénario ne prétend pas mesurer la précision du détecteur préentraîné.
"""

import json
import os
import time
from pathlib import Path

import av
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp" / "recette"
WORK.mkdir(parents=True, exist_ok=True)
os.environ["VISION_DATA_DIR"] = str(WORK)

from PySide6.QtWidgets import QApplication

from vision.core.fingerprint import fingerprint
from vision.core.models import AnalysisConfig, Detection, Project, SpatialRule
from vision.core.paths import DEFAULT_MODEL
from vision.exports.bundle import export_bundle
from vision.pipeline.engine import AnalysisEngine
from vision.storage.project import save_project
from vision.storage.repository import session_info
from vision.storage.session import SessionStore
from vision.tracking.baseline import IoUTracker
from vision.tracking.tracker import MultiObjectTracker
from vision.ui.theme import apply_theme
from vision.ui.window import MainWindow
from vision.video.reader import VideoReader


def reference(index):
    x = 100 + index * 9
    y = 1100 - index * 8
    return [
        Detection((x, 295, x + 110, 355), 2, "car", 1.0),
        Detection((y, 475, y + 34, 560), 0, "person", 1.0),
    ]


class ReferenceDetector:
    def detect(self, frame):
        return reference(frame.index)


def generate_source():
    source = WORK / "sequence-reference.mp4"
    truth = []
    with av.open(str(source), "w") as output:
        stream = output.add_stream("libx264", rate=20)
        stream.width, stream.height, stream.pix_fmt = 1280, 720, "yuv420p"
        for i in range(110):
            image = np.full((720, 1280, 3), (38, 48, 65), np.uint8)
            cv2.rectangle(image, (0, 260), (1280, 410), (73, 81, 91), -1)
            cv2.rectangle(image, (0, 430), (1280, 600), (74, 88, 70), -1)
            for x in range(0, 1280, 100):
                cv2.rectangle(image, (x, 380), (x + 55, 385), (215, 217, 222), -1)
            for x in range(60, 1250, 180):
                cv2.rectangle(image, (x, 50), (x + 120, 220), (83, 99, 120), -1)
                for dy in (80, 130, 180):
                    cv2.rectangle(image, (x + 15, dy), (x + 45, dy + 18), (196, 190, 160), -1)
                    cv2.rectangle(image, (x + 70, dy), (x + 100, dy + 18), (196, 190, 160), -1)
            detections = reference(i)
            car, person = detections
            a, b, c, d = map(int, car.bbox)
            cv2.rectangle(image, (a, b), (c, d), (215, 163, 55), -1)
            cv2.rectangle(image, (a + 20, b + 8), (c - 20, d - 18), (222, 227, 235), -1)
            cv2.circle(image, (a + 20, d), 10, (18, 25, 32), -1)
            cv2.circle(image, (c - 20, d), 10, (18, 25, 32), -1)
            a, b, c, d = map(int, person.bbox)
            cv2.circle(image, ((a + c) // 2, b + 12), 12, (195, 205, 230), -1)
            cv2.rectangle(image, (a + 6, b + 27), (c - 6, d - 25), (82, 205, 156), -1)
            cv2.line(image, ((a + c) // 2, d - 27), (a + 6, d), (195, 205, 230), 5)
            cv2.line(image, ((a + c) // 2, d - 27), (c - 6, d), (195, 205, 230), 5)
            cv2.putText(
                image,
                "SEQUENCE SYNTHETIQUE - REFERENCE DE SUIVI",
                (35, 660),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (205, 215, 230),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                image,
                f"Frame {i:03} | {i / 20:.2f} s",
                (35, 695),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (148, 163, 184),
                1,
                cv2.LINE_AA,
            )
            truth.append(
                {
                    "frame": i,
                    "timestamp": i / 20,
                    "objects": [
                        {
                            "track_id": j + 1,
                            "class_id": d.class_id,
                            "label": d.label,
                            "bbox": d.bbox,
                        }
                        for j, d in enumerate(detections)
                    ],
                }
            )
            for packet in stream.encode(av.VideoFrame.from_ndarray(image, format="bgr24")):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)
    (WORK / "annotations.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return source


def analyze(source):
    rules = [
        SpatialRule(
            id="reference-line",
            name="Passage central",
            kind="line",
            points=[(640, 260), (640, 600)],
        ),
        SpatialRule(
            id="reference-zone",
            name="Zone de présence",
            kind="zone",
            points=[(320, 280), (850, 280), (850, 395), (320, 395)],
            dwell_seconds=1,
        ),
    ]
    database = WORK / "vision.sqlite3"
    if database.exists():
        database.unlink()
    ids = []
    for method, tracker in [("kalman", MultiObjectTracker), ("iou", IoUTracker)]:
        config = AnalysisConfig(model_path=str(DEFAULT_MODEL), min_hits=1, tracker=method)
        store = SessionStore(database, str(source), config)
        store.set_details(
            {
                "rules": [r.model_dump() for r in rules],
                "source_sha256": fingerprint(source),
                "peak_memory_mb": 0,
                "detector_protocol": "annotations synthétiques de référence",
                "classes": {"car": 1, "person": 1},
            }
        )
        engine = AnalysisEngine(ReferenceDetector(), tracker(config), rules)
        with VideoReader(str(source)) as reader:
            while (frame := reader.read()) is not None:
                store.append_result(engine.process(frame))
        store.close("completed")
        ids.append(store.id)
    save_project(
        Project(
            name="Séquence de référence",
            source_path=str(source),
            config=config,
            rules=[r.model_dump() for r in rules],
        ),
        WORK / "reference.vision.json",
    )
    return database, ids


def screenshots(database, sid):
    app = QApplication.instance() or QApplication([])
    apply_theme(app)
    window = MainWindow()
    window.show()
    info = session_info(database, sid)
    window.load_session(info, False)
    deadline = time.time() + 10
    while window.canvas.image is None and time.time() < deadline:
        app.processEvents()
        time.sleep(0.02)
    window.seek_to(62)
    deadline = time.time() + 10
    while window.frame_index != 62 and time.time() < deadline:
        app.processEvents()
        time.sleep(0.02)
    for _ in range(30):
        app.processEvents()
        time.sleep(0.02)
    previews = ROOT / "docs" / "captures"
    previews.mkdir(exist_ok=True)
    window.grab().save(str(previews / "atelier-1500.png"))
    window.resize(1280, 800)
    for _ in range(10):
        app.processEvents()
        time.sleep(0.02)
    window.grab().save(str(previews / "atelier-1280.png"))
    window.close()
    deadline = time.time() + 10
    while window.isVisible() and time.time() < deadline:
        app.processEvents()
        time.sleep(0.02)


if __name__ == "__main__":
    source = generate_source()
    database, ids = analyze(source)
    export = WORK / "export"
    if export.exists():
        # Ne supprime que les fichiers connus créés par ce scénario dans son dossier.
        for name in (
            "session.json",
            "evenements.csv",
            "comptages.csv",
            "trajectoires.csv",
            "mesures-trajectoires.csv",
            "resultats.json",
            "rapport.pdf",
            "video-annotee.mp4",
            "manifest.json",
            "INCOMPLET.txt",
        ):
            (export / name).unlink(missing_ok=True)
        export.rmdir()
    result = export_bundle(database, ids[0], export, video=True)
    screenshots(database, ids[0])
    import shutil

    output_pdf = ROOT / "output" / "pdf"
    output_pdf.mkdir(parents=True, exist_ok=True)
    shutil.copy2(result / "rapport.pdf", output_pdf / "rapport-validation.pdf")
    print(
        json.dumps(
            {
                "session": ids[0],
                "counts": session_info(database, ids[0])["counts"],
                "export": str(result),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
