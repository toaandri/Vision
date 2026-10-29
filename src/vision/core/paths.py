import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = Path(os.environ.get("VISION_DATA_DIR", str(ROOT / "data")))
DATABASE = DATA / "vision.sqlite3"
DEFAULT_MODEL = ROOT / "models" / "yolo11n.pt"
