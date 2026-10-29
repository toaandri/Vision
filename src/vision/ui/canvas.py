import math
from collections import defaultdict, deque

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from vision.analysis.geometry import center
from vision.analysis.overlay import LABELS
from vision.ui.surfaces import icon


class VideoCanvas(QWidget):
    geometry_created = Signal(str, object)
    geometry_edited = Signal(str, object)
    hint = Signal(str)
    open_requested = Signal()
    file_dropped = Signal(str)
    mode_changed = Signal(str)
    geometry_progress = Signal(int)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 260)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Vidéo et éditeur de règles spatiales")
        self.image = None
        self.points, self.rules, self.pending = [], [], []
        self.mode = None
        self.selected = None
        self.drag_vertex = None
        self.layers = dict.fromkeys(["boxes", "labels", "ids", "trails", "rules"], True)
        self.history = defaultdict(lambda: deque(maxlen=80))
        self.zoom = 1.0
        self.last_frame = -1
        self.pan = QPointF(0, 0)
        self.pan_anchor = None
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.addStretch()
        self.empty_panel = QFrame()
        self.empty_panel.setObjectName("emptyPanel")
        body = QVBoxLayout(self.empty_panel)
        body.setSpacing(15)
        glyph = QLabel()
        glyph.setPixmap(icon("film-light").pixmap(54, 54))
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Commencez par une vidéo")
        title.setObjectName("emptyTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setWordWrap(True)
        copy = QLabel("Ouvrez un fichier ou déposez-le ici.\nVotre vidéo reste sur cet ordinateur.")
        copy.setObjectName("emptyCopy")
        copy.setAlignment(Qt.AlignmentFlag.AlignCenter)
        copy.setWordWrap(True)
        self.empty_open = QPushButton("Ouvrir une vidéo")
        self.empty_open.setObjectName("primary")
        self.empty_open.setIcon(icon("folder-light"))
        self.empty_open.clicked.connect(self.open_requested.emit)
        self.empty_open.setMaximumWidth(230)
        for widget in (glyph, title, copy):
            body.addWidget(widget)
        body.addWidget(self.empty_open, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_panel)
        layout.addStretch()

    def set_frame(self, image, points, index):
        self.empty_panel.hide()
        if index != self.last_frame + 1:
            self.history.clear()
        self.image, self.points, self.last_frame = image, points, index
        for p in points:
            if p["state"] == "terminated":
                self.history.pop(p["track_id"], None)
            elif p["state"] != "lost":
                self.history[p["track_id"]].append(QPointF(*center(p["bbox"])))
        self.update()

    def clear_frame(self):
        self.image = None
        self.points = []
        self.last_frame = -1
        self.history.clear()
        self.empty_panel.show()
        self.update()

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            from pathlib import Path

            if Path(urls[0].toLocalFile()).suffix.lower() in (
                ".mp4",
                ".mov",
                ".avi",
                ".mkv",
                ".webm",
            ):
                event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            from pathlib import Path

            file = urls[0].toLocalFile()
            if Path(file).suffix.lower() in (".mp4", ".mov", ".avi", ".mkv", ".webm"):
                self.file_dropped.emit(file)
                event.acceptProposedAction()

    def transform_info(self):
        if self.image is None:
            return 1, 0, 0
        scale = (
            min(self.width() / self.image.width(), self.height() / self.image.height()) * self.zoom
        )
        return (
            scale,
            (self.width() - self.image.width() * scale) / 2 + self.pan.x(),
            (self.height() - self.image.height() * scale) / 2 + self.pan.y(),
        )

    def image_point(self, position):
        if self.image is None:
            return None
        scale, x, y = self.transform_info()
        px, py = (position.x() - x) / scale, (position.y() - y) / scale
        if 0 <= px <= self.image.width() and 0 <= py <= self.image.height():
            return float(px), float(py)
        return None

    def begin_drawing(self, kind):
        if self.image is None:
            self.hint.emit("Ouvrez une vidéo avant de dessiner.")
            return
        self.mode, self.pending, self.selected = kind, [], None
        self.mode_changed.emit(kind)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.hint.emit(
            "Ligne : cliquez deux points."
            if kind == "line"
            else "Zone : cliquez les sommets, puis Entrée ou clic droit pour terminer."
        )
        self.update()

    def cancel_drawing(self):
        self.mode, self.pending, self.drag_vertex = None, [], None
        self.mode_changed.emit("")
        self.geometry_progress.emit(0)
        self.unsetCursor()
        self.update()

    def finish_polygon(self):
        if self.mode == "zone" and len(self.pending) >= 3:
            points = self.pending.copy()
            self.cancel_drawing()
            self.geometry_created.emit("zone", points)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancel_drawing()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.finish_polygon()
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event):
        self.zoom = max(1, min(4, self.zoom * (1.15 if event.angleDelta().y() > 0 else 1 / 1.15)))
        if self.zoom == 1:
            self.pan = QPointF(0, 0)
        self.update()

    def mousePressEvent(self, event):
        self.setFocus()
        point = self.image_point(event.position())
        if event.button() == Qt.MouseButton.MiddleButton:
            self.pan_anchor = event.position()
            return
        if event.button() == Qt.MouseButton.RightButton:
            self.finish_polygon()
            return
        if point is None or event.button() != Qt.MouseButton.LeftButton:
            return
        if self.mode:
            self.pending.append(point)
            self.geometry_progress.emit(len(self.pending))
            if self.mode == "line" and len(self.pending) == 2:
                points = self.pending.copy()
                self.cancel_drawing()
                self.geometry_created.emit("line", points)
            self.update()
        elif self.selected:
            for r in self.rules:
                if r.id == self.selected:
                    scale, _, _ = self.transform_info()
                    for i, vertex in enumerate(r.points):
                        if math.dist(vertex, point) * scale < 14:
                            self.drag_vertex = (r, i, r.points.copy())
                            break

    def mouseMoveEvent(self, event):
        if self.pan_anchor is not None:
            self.pan += event.position() - self.pan_anchor
            self.pan_anchor = event.position()
            self.update()
        elif self.drag_vertex:
            point = self.image_point(event.position())
            if point is not None:
                r, i, original = self.drag_vertex
                r.points[i] = point
                self.update()

    def mouseReleaseEvent(self, event):
        self.pan_anchor = None
        if self.drag_vertex:
            r, i, original = self.drag_vertex
            edited = r.points.copy()
            r.points = original
            self.drag_vertex = None
            self.geometry_edited.emit(r.id, edited)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#102632"))
        if self.image is None:
            painter.setPen(QPen(QColor("#2e4d5c"), 1))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(24, 22, -24, -22), 14, 14)
            return
        scale, x, y = self.transform_info()
        painter.translate(x, y)
        painter.scale(scale, scale)
        painter.setClipRect(QRectF(0, 0, self.image.width(), self.image.height()))
        painter.drawImage(QPointF(0, 0), self.image)
        font = QFont("Segoe UI")
        font.setPixelSize(max(1, int(13 / scale)))
        painter.setFont(font)
        for p in self.points:
            if p["state"] in ("lost", "terminated"):
                continue
            color = QColor("#34d399") if p["state"] == "confirmed" else QColor("#cbd5e1")
            painter.setPen(QPen(color, 2 / scale))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            x1, y1, x2, y2 = p["bbox"]
            if self.layers["trails"] and len(self.history[p["track_id"]]) > 1:
                painter.drawPolyline(QPolygonF(list(self.history[p["track_id"]])))
            if self.layers["boxes"]:
                painter.drawRect(QRectF(x1, y1, x2 - x1, y2 - y1))
            text = []
            if self.layers["ids"]:
                text.append(f"#{p['track_id']}")
            if self.layers["labels"]:
                text.append(f"{LABELS.get(p['label'], p['label'])} {p.get('confidence', 1):.0%}")
            if text:
                label = " · ".join(text)
                width = painter.fontMetrics().horizontalAdvance(label) + 12 / scale
                rectangle = QRectF(max(0, x1), max(0, y1 - 26 / scale), width, 24 / scale)
                painter.fillRect(rectangle, QColor("#0b1220"))
                painter.drawText(rectangle, Qt.AlignmentFlag.AlignCenter, label)
        if self.layers["rules"]:
            for rule in self.rules:
                color = QColor("#a78bfa") if rule.kind == "zone" else QColor("#fbbf24")
                if not rule.enabled:
                    color = QColor("#64748b")
                painter.setPen(QPen(color, (3 if rule.id == self.selected else 2) / scale))
                vertices = [QPointF(*p) for p in rule.points]
                if rule.kind == "zone":
                    fill = QColor(color)
                    fill.setAlpha(35)
                    painter.setBrush(fill)
                    painter.drawPolygon(QPolygonF(vertices))
                else:
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawLine(*vertices)
                    a, b = rule.points
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    length = math.hypot(dx, dy)
                    # Flèche de référence A→B stable ; le filtre de sens reste un paramètre.
                    normal = QPointF(-dy / length, dx / length)
                    mid = (vertices[0] + vertices[1]) / 2
                    end = mid + normal * (25 / scale)
                    painter.drawLine(mid, end)
                    perp = QPointF(-normal.y(), normal.x())
                    painter.drawLine(end, end - normal * (8 / scale) + perp * (5 / scale))
                    painter.drawLine(end, end - normal * (8 / scale) - perp * (5 / scale))
                painter.drawText(vertices[0] + QPointF(8 / scale, -10 / scale), rule.name)
                if rule.id == self.selected:
                    painter.setBrush(color)
                    for vertex in vertices:
                        painter.drawEllipse(vertex, 5 / scale, 5 / scale)
        if self.pending:
            painter.setPen(QPen(QColor("#38bdf8"), 2 / scale))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolyline(QPolygonF([QPointF(*p) for p in self.pending]))
            for p in self.pending:
                painter.drawEllipse(QPointF(*p), 4 / scale, 4 / scale)
