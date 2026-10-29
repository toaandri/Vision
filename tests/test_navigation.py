import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage

from vision.ui.theme import apply_theme
from vision.ui.window import MainWindow


@pytest.fixture
def window(qtbot, qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("vision.ui.window.DATA", tmp_path / "state")
    monkeypatch.setattr("vision.ui.window.DATABASE", tmp_path / "sessions.sqlite3")
    apply_theme(qapp)
    instance = MainWindow()
    qtbot.addWidget(instance)
    instance.resize(1280, 800)
    instance.show()
    return instance


def ready(window):
    image = QImage(640, 360, QImage.Format.Format_RGB888)
    image.fill(Qt.GlobalColor.black)
    window.source = "reference.mp4"
    window.canvas.set_frame(image, [], 0)
    window.set_busy(False)


def test_initial_guidance_and_empty_results(window, qtbot):
    assert "première vidéo" in window.guide_title.text()
    assert not window.shell.step_buttons[1].isEnabled()
    assert not window.shell.step_buttons[2].isEnabled()
    qtbot.mouseClick(window.shell.nav_buttons["results"], Qt.MouseButton.LeftButton)
    assert window.shell.current_page == "results"
    assert window.results_empty.isVisible()
    assert window.shell.step_buttons[3].isChecked()
    qtbot.mouseClick(
        window.review_video, Qt.MouseButton.LeftButton
    ) if window.review_video.isEnabled() else window.shell.navigate("atelier")
    assert window.shell.current_page == "atelier"


def test_sessions_page_is_visible_and_empty_actions_are_disabled(window):
    window.shell.navigate("sessions")
    assert window.history_list.isVisible()
    assert window.sessions_empty.isVisible()
    assert not window.reopen_button.isEnabled()
    assert not window.reproduce_button.isEnabled()


def test_stages_select_matching_context_without_losing_frame(window, qtbot):
    ready(window)
    image = window.canvas.image
    qtbot.mouseClick(window.shell.step_buttons[1], Qt.MouseButton.LeftButton)
    assert window.shell.inspector_tabs.currentIndex() == 1
    assert window.shell.step_buttons[1].isChecked()
    assert "Préparation" in window.breadcrumb.text()
    qtbot.mouseClick(window.shell.step_buttons[2], Qt.MouseButton.LeftButton)
    assert window.shell.inspector_tabs.currentIndex() == 2
    assert window.canvas.image is image
    window.shell.navigate("results")
    window.shell.navigate("atelier")
    assert window.shell.inspector_tabs.currentIndex() == window.shell.current_stage


def test_profiles_and_advanced_settings_preserve_custom_values(window, qtbot):
    ready(window)
    window.shell.stage(2)
    assert not window.advanced_panel.isVisible()
    window.profile.setCurrentIndex(1)
    assert window.config().image_size == 416
    assert window.config().confidence == 0.4
    window.confidence.setValue(0.55)
    assert window.profile.currentText() == "Personnalisé"
    qtbot.mouseClick(window.advanced_toggle, Qt.MouseButton.LeftButton)
    assert window.advanced_panel.isVisible()
    window.max_age.setValue(27)
    qtbot.mouseClick(window.advanced_toggle, Qt.MouseButton.LeftButton)
    assert not window.advanced_panel.isVisible()
    assert window.config().max_age == 27


def test_live_analysis_allows_results_but_locks_preparation(window):
    ready(window)
    window.session_id = "live"
    window.shell.busy_analysis = True
    window.shell.stage(2)
    window.shell.refresh()
    assert not window.shell.step_buttons[1].isEnabled()
    window.shell.navigate("results")
    assert window.shell.current_page == "results"
    window.shell.navigate("atelier")
    assert window.shell.current_stage == 2
    assert window.shell.inspector_tabs.currentIndex() == 2
    window.shell.navigate("results")
    window.shell.stage(2)
    assert window.shell.current_page == "atelier"
    assert window.shell.inspector_tabs.currentIndex() == 2
    window.shell.busy_analysis = False
    window.shell.refresh()


def test_explicit_polygon_completion_and_display_menu(window, qtbot, monkeypatch):
    ready(window)
    created = []
    window.canvas.geometry_created.disconnect()
    window.canvas.geometry_created.connect(lambda kind, points: created.append((kind, points)))
    window.shell.draw("zone")
    assert window.cancel_shape.isVisible()
    assert not window.finish_zone.isEnabled()
    scale, x, y = window.canvas.transform_info()
    for px, py in ((100, 100), (300, 100), (300, 250)):
        qtbot.mouseClick(
            window.canvas,
            Qt.MouseButton.LeftButton,
            pos=QPoint(round(x + px * scale), round(y + py * scale)),
        )
    assert window.finish_zone.isEnabled()
    qtbot.mouseClick(window.finish_zone, Qt.MouseButton.LeftButton)
    assert len(created) == 1 and created[0][0] == "zone"
    assert not window.cancel_shape.isVisible()
    window.layer_checks["boxes"].setChecked(False)
    assert window.canvas.layers["boxes"] is False
    window.shell.fit_view()
    assert window.canvas.zoom == 1


def test_events_show_rule_and_class_directly_and_review_video(window, qtbot, monkeypatch):
    ready(window)
    window.session_id = "session"
    window.event_buffer.append(
        dict(
            timestamp=1.2,
            kind="crossing",
            rule_name="Entrée parking",
            label="car",
            track_id=7,
            frame=12,
            direction="negative_to_positive",
            duration=0,
        )
    )
    window.render_events()
    assert window.event_table.columnCount() == 5
    assert window.event_table.item(0, 2).text() == "Entrée parking"
    assert window.event_table.item(0, 3).text() == "Voiture"
    window.shell.navigate("results")
    frames = []
    monkeypatch.setattr(window, "seek_to", frames.append)
    window.jump_event(0, 2)
    assert frames == [12]
    assert window.shell.current_page == "atelier"


def test_viewport_does_not_overlap_controls_at_compact_size(window, qtbot):
    ready(window)
    window.resize(1100, 760)
    qtbot.wait(50)
    assert window.canvas.geometry().bottom() < window.timeline.geometry().top()
    assert window.timeline.geometry().bottom() < window.play.geometry().top()
    assert window.canvas.width() >= 360
