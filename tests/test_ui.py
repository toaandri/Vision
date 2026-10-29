from vision.ui.window import MainWindow


def test_window_starts_without_model(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.open_button.isEnabled()
    assert not window.analyze.isEnabled()
    assert not window.play.isEnabled()
