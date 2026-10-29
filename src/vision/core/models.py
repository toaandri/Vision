from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import Literal
from uuid import uuid4

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, Field, model_validator

BBox = tuple[float, float, float, float]


@dataclass(frozen=True)
class Frame:
    index: int
    timestamp: float
    image: NDArray[np.uint8]


@dataclass(frozen=True)
class Detection:
    bbox: BBox
    class_id: int
    label: str
    confidence: float


class TrackState(str, Enum):
    TENTATIVE = "tentative"
    CONFIRMED = "confirmed"
    LOST = "lost"
    TERMINATED = "terminated"


@dataclass(frozen=True)
class TrackPoint:
    track_id: int
    frame: int
    timestamp: float
    bbox: BBox
    label: str
    state: TrackState
    confidence: float = 1.0
    class_id: int = 0


class AnalysisConfig(BaseModel):
    model_path: str = ""
    confidence: float = Field(default=0.35, ge=0, le=1)
    nms_iou: float = Field(default=0.45, ge=0, le=1)
    classes: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 5])
    device: str = "cpu"
    max_age: int = Field(default=15, ge=0)
    min_hits: int = Field(default=3, ge=1)
    association_iou: float = Field(default=0.2, ge=0, le=1)
    tracker: Literal["kalman", "iou"] = "kalman"
    image_size: int = Field(default=640, ge=160, le=1920)


class SpatialRule(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["line", "zone"]
    points: list[tuple[float, float]] = Field(max_length=256)
    target: str = "all"
    enabled: bool = True
    direction: Literal["both", "negative_to_positive", "positive_to_negative"] = "both"
    dwell_seconds: float = Field(default=3.0, ge=0, le=86400)
    hysteresis: float = Field(default=3.0, ge=0)
    cooldown: float = Field(default=0.5, ge=0)

    @model_validator(mode="after")
    def valid_geometry(self):
        if any(not isfinite(v) or v < 0 for point in self.points for v in point):
            raise ValueError("Les coordonnées doivent être finies et positives.")
        if self.kind == "line":
            if len(self.points) != 2 or self.points[0] == self.points[1]:
                raise ValueError("Une ligne exige deux points distincts.")
        elif len(self.points) < 3:
            raise ValueError("Une zone exige au moins trois sommets.")
        else:
            if len(set(self.points)) != len(self.points):
                raise ValueError("Les sommets d’une zone doivent être distincts.")
            from vision.analysis.geometry import segments_intersect

            count = len(self.points)
            for i in range(count):
                for j in range(i + 1, count):
                    if j == i + 1 or (i == 0 and j == count - 1):
                        continue
                    if segments_intersect(
                        self.points[i],
                        self.points[(i + 1) % count],
                        self.points[j],
                        self.points[(j + 1) % count],
                    ):
                        raise ValueError("Les côtés de la zone ne doivent pas se croiser.")
            area = sum(
                a[0] * b[1] - b[0] * a[1]
                for a, b in zip(self.points, self.points[1:] + self.points[:1])
            )
            if abs(area) < 1:
                raise ValueError("La zone doit avoir une surface non nulle.")
        return self


@dataclass(frozen=True)
class EventRecord:
    id: str
    rule_id: str
    rule_name: str
    track_id: int
    label: str
    timestamp: float
    frame: int
    kind: str
    direction: str = ""
    duration: float = 0.0


class Project(BaseModel):
    format_version: int = 1
    name: str = "Sans titre"
    source_path: str = ""
    config: AnalysisConfig = Field(default_factory=AnalysisConfig)
    zones: list[dict] = Field(default_factory=list)
    lines: list[dict] = Field(default_factory=list)
    rules: list[dict] = Field(default_factory=list)
