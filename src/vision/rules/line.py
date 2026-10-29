from dataclasses import dataclass, field

from vision.analysis.geometry import signed_distance


@dataclass
class LineCrossingRule:
    """Première règle : ligne finie, bande d'hystérésis en pixels."""

    start: tuple[float, float]
    end: tuple[float, float]
    hysteresis: float = 3.0
    _sides: dict[int, tuple[int, tuple[float, float]]] = field(default_factory=dict)

    def __post_init__(self):
        signed_distance(self.start, self.start, self.end)
        if self.hysteresis < 0:
            raise ValueError("L'hystérésis doit être positive.")

    def update(self, track_id: int, point: tuple[float, float]) -> str | None:
        distance = signed_distance(point, self.start, self.end)
        if abs(distance) <= self.hysteresis:
            return None
        side = 1 if distance > 0 else -1
        previous = self._sides.get(track_id)
        self._sides[track_id] = side, point
        if previous is None or previous[0] == side:
            return None
        old_point = previous[1]
        old_distance = signed_distance(old_point, self.start, self.end)
        fraction = old_distance / (old_distance - distance)
        crossing = (
            old_point[0] + fraction * (point[0] - old_point[0]),
            old_point[1] + fraction * (point[1] - old_point[1]),
        )
        dx, dy = self.end[0] - self.start[0], self.end[1] - self.start[1]
        projection = ((crossing[0] - self.start[0]) * dx + (crossing[1] - self.start[1]) * dy) / (
            dx * dx + dy * dy
        )
        if 0 <= projection <= 1:
            return "negative_to_positive" if side > 0 else "positive_to_negative"
        return None

    def forget(self, track_id: int) -> None:
        self._sides.pop(track_id, None)
