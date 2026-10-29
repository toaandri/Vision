from pathlib import Path
from typing import Any

import av
import numpy as np

from vision.core.models import Frame


class VideoReader:
    """Décodage FFmpeg via PyAV, timestamps PTS et navigation exacte par frame."""

    def __init__(self, path: str):
        if not Path(path).is_file():
            raise ValueError("Le fichier vidéo n'existe pas.")
        self.path = path
        self.container: Any
        try:
            self._open()
            self.stream = self.container.streams.video[0]
            self.fps = float(self.stream.average_rate or self.stream.guessed_rate or 25)
            self.width, self.height = self.stream.width, self.stream.height
            self.duration = (
                float(self.stream.duration * self.stream.time_base)
                if self.stream.duration is not None
                else float(self.container.duration or 0) / av.time_base
            )
            self.count = int(self.stream.frames or round(self.duration * self.fps))
            self.codec = self.stream.codec_context.name
            self.index = 0
            self._origin: float | None = None
            self._last_timestamp = -1.0
        except Exception as exc:
            self.close()
            raise ValueError("Vidéo illisible, corrompue ou sans piste vidéo.") from exc

    def _open(self):
        self.container = av.open(self.path)
        if not self.container.streams.video:
            raise ValueError("Aucune piste vidéo.")
        self._frames = self.container.decode(video=0)

    def read(self) -> Frame | None:
        try:
            decoded = next(self._frames)
        except StopIteration:
            if self.stream.frames and self.index < self.stream.frames:
                raise ValueError(f"Décodage interrompu à l'image {self.index}.")
            return None
        except Exception as exc:
            raise ValueError(f"Erreur de décodage à l'image {self.index}.") from exc
        raw_time = float(decoded.pts * decoded.time_base) if decoded.pts is not None else None
        if self._origin is None:
            self._origin = raw_time or 0.0
        timestamp = (
            raw_time - (self._origin or 0.0) if raw_time is not None else self.index / self.fps
        )
        if not np.isfinite(timestamp) or timestamp <= self._last_timestamp:
            timestamp = max(self.index / self.fps, self._last_timestamp + 1 / self.fps)
        frame = Frame(self.index, timestamp, decoded.to_ndarray(format="bgr24"))
        self._last_timestamp = timestamp
        self.index += 1
        return frame

    def seek(self, index: int, cancelled=None) -> None:
        index = max(0, min(int(index), max(0, self.count - 1)))
        self.close()
        self._open()
        self.stream = self.container.streams.video[0]
        self.index = 0
        self._origin = None
        self._last_timestamp = -1.0
        for _ in range(index):
            if cancelled is not None and cancelled.is_set():
                return
            if self.read() is None:
                break

    def close(self):
        if getattr(self, "container", None) is not None:
            self.container.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
