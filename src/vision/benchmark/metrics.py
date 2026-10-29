from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class LatencySummary:
    frames: int
    mean_ms: float
    p95_ms: float
    processing_fps: float


def summarize(latencies: list[float]) -> LatencySummary:
    if not latencies or any(value <= 0 for value in latencies):
        raise ValueError("Fournir des latences strictement positives.")
    mean = float(np.mean(latencies))
    return LatencySummary(
        len(latencies), mean * 1000, float(np.percentile(latencies, 95)) * 1000, 1 / mean
    )
