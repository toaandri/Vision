"""Vérifie les runtimes et une inférence locale sans vidéo privée."""

from importlib.metadata import version
from pathlib import Path

import numpy as np
import onnxruntime
import torch

from vision.core.models import AnalysisConfig, Frame
from vision.detection.yolo import YoloDetector

for name in ("numpy", "opencv-python", "PySide6", "scipy", "onnxruntime", "ultralytics"):
    print(f"{name} : {version(name)}")
print(f"ONNX : {onnxruntime.get_available_providers()}")
print(f"GPU CUDA disponible : {torch.cuda.is_available()}")
model = Path("models/yolo11n.pt")
if not model.is_file():
    raise SystemExit("Modèle absent : exécuter scripts/download-model.ps1")
detector = YoloDetector(AnalysisConfig(model_path=str(model)))
result = detector.detect(Frame(0, 0, np.zeros((320, 320, 3), dtype=np.uint8)))
print(f"Inférence CPU locale réussie : {len(result)} détection(s) sur image synthétique.")

# Vérifier aussi le modèle dans le véritable thread vidéo, sans fenêtre ni données privées.
import time

import av
from PySide6.QtCore import QCoreApplication

from vision.storage.repository import session_info
from vision.ui.worker import VideoWorker

work = Path("tmp/verification")
work.mkdir(parents=True, exist_ok=True)
source = work / "source-h264.mp4"
with av.open(str(source), "w") as output:
    stream = output.add_stream("libx264", rate=10)
    stream.width, stream.height, stream.pix_fmt = 320, 240, "yuv420p"
    for _ in range(8):
        frame = av.VideoFrame.from_ndarray(np.zeros((240, 320, 3), np.uint8), format="bgr24")
        for packet in stream.encode(frame):
            output.mux(packet)
    for packet in stream.encode():
        output.mux(packet)
app = QCoreApplication.instance() or QCoreApplication([])
database = work / "model.sqlite3"
worker = VideoWorker(
    str(source), AnalysisConfig(model_path=str(model.resolve()), image_size=320), database=database
)
ids, errors = [], []
worker.packet.connect(lambda _: worker.acknowledged.set())
worker.session_created.connect(ids.append)
worker.error.connect(errors.append)
worker.start()
deadline = time.time() + 60
while worker.isRunning() and time.time() < deadline:
    app.processEvents()
    time.sleep(0.01)
if worker.isRunning():
    worker.stop_requested.set()
    worker.acknowledged.set()
    worker.wait(10000)
    raise SystemExit("Délai dépassé pendant la vérification du modèle en thread.")
app.processEvents()
if errors or not ids:
    raise SystemExit("Échec du worker : " + str(errors))
info = session_info(database, ids[0])
assert info["status"] == "completed" and info["metrics"]["frames"] == 8
print(
    f"Modèle en thread : 8 images H.264 analysées et enregistrées, {info['metrics']['fps']:.1f} FPS moteur."
)
