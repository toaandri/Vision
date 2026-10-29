import os
from pathlib import Path

from vision.core.models import AnalysisConfig, Detection, Frame


class YoloDetector:
    """Charge uniquement un modèle local explicitement sélectionné."""

    def __init__(self, config: AnalysisConfig):
        path = Path(config.model_path)
        if not path.is_file() or path.suffix.lower() != ".pt":
            raise ValueError("Sélectionne un modèle YOLO local au format .pt.")
        os.environ["YOLO_OFFLINE"] = "true"
        os.environ["YOLO_AUTOINSTALL"] = "false"
        os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(".cache/ultralytics").resolve()))
        Path(os.environ["YOLO_CONFIG_DIR"]).mkdir(parents=True, exist_ok=True)
        from ultralytics import YOLO, settings

        settings.update({"sync": False})

        self.model = YOLO(str(path), task="detect")
        self.config = config

    def detect(self, frame: Frame) -> list[Detection]:
        result = self.model.predict(
            frame.image,
            conf=self.config.confidence,
            iou=self.config.nms_iou,
            classes=self.config.classes or None,
            device=self.config.device,
            verbose=False,
            imgsz=self.config.image_size,
        )[0]
        detections = []
        for box in result.boxes:
            x1, y1, x2, y2 = map(float, box.xyxy[0].tolist())
            class_id = int(box.cls[0])
            detections.append(
                Detection((x1, y1, x2, y2), class_id, result.names[class_id], float(box.conf[0]))
            )
        return detections
