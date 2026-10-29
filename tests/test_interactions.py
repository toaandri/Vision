from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QImage

from vision.core.models import SpatialRule
from vision.ui.canvas import VideoCanvas
from vision.ui.rule_dialog import RuleDialog
from vision.ui.theme import apply_theme


def test_canvas_coordinate_mapping_and_line(qtbot):
    canvas = VideoCanvas()
    qtbot.addWidget(canvas)
    canvas.resize(800, 600)
    image = QImage(160, 90, QImage.Format.Format_RGB888)
    image.fill(Qt.GlobalColor.black)
    canvas.set_frame(image, [], 0)
    canvas.show()
    assert canvas.image_point(QPointF(400, 300)) == (80, 45)
    assert canvas.image_point(QPointF(1, 1)) is None
    canvas.begin_drawing("line")
    with qtbot.waitSignal(canvas.geometry_created) as emitted:
        qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=QPoint(200, 200))
        qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=QPoint(600, 400))
    assert emitted.args[0] == "line"
    assert len(emitted.args[1]) == 2


def test_polygon_completion_and_cancel(qtbot):
    canvas = VideoCanvas()
    qtbot.addWidget(canvas)
    canvas.resize(600, 400)
    image = QImage(600, 400, QImage.Format.Format_RGB888)
    image.fill(Qt.GlobalColor.black)
    canvas.set_frame(image, [], 0)
    canvas.show()
    canvas.begin_drawing("zone")
    for x, y in ((100, 100), (300, 100), (300, 300), (100, 300)):
        qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=QPoint(x, y))
    with qtbot.waitSignal(canvas.geometry_created) as emitted:
        qtbot.keyClick(canvas, Qt.Key.Key_Return)
    assert len(emitted.args[1]) == 4
    canvas.begin_drawing("line")
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert canvas.mode is None


def test_rule_dialog_preserves_identity_and_changes_settings(qtbot):
    rule = SpatialRule(name="Zone", kind="zone", points=[(0, 0), (100, 0), (100, 100), (0, 100)])
    dialog = RuleDialog(rule)
    qtbot.addWidget(dialog)
    dialog.name.setText("Parking")
    dialog.dwell.setValue(7)
    dialog.enabled.setChecked(False)
    changed = dialog.value()
    assert changed.id == rule.id and changed.name == "Parking"
    assert changed.dwell_seconds == 7 and not changed.enabled


def test_theme_provides_light_readable_controls(qapp):
    from PySide6.QtGui import QPalette

    apply_theme(qapp)
    assert qapp.palette().color(QPalette.ColorRole.Base).name() == "#ffffff"
