"""Captures de la vraie interface sur la séquence de recette locale."""

import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp" / "recette"
os.environ["VISION_DATA_DIR"] = str(WORK)

from PySide6.QtWidgets import QApplication

from vision.storage.repository import session_info, sessions
from vision.ui.theme import apply_theme
from vision.ui.window import MainWindow


def settle(app, seconds=0.2):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)


def capture(window, name):
    settle(QApplication.instance())
    target = ROOT / "docs" / "captures" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not window.grab().save(str(target)):
        raise RuntimeError("Capture impossible.")


def main():
    database = WORK / "vision.sqlite3"
    if not database.is_file():
        raise SystemExit(
            "Exécutez scripts/validate_workflow.py pour préparer la séquence de recette."
        )
    app = QApplication([])
    apply_theme(app)
    window = MainWindow()
    window.resize(1440, 920)
    window.show()
    capture(window, "refonte-accueil.png")
    sid = sessions(database)[-1]["id"]
    window.load_session(session_info(database, sid), False)
    deadline = time.monotonic() + 15
    while window.canvas.image is None and time.monotonic() < deadline:
        settle(app, 0.02)
    window.seek_to(62)
    deadline = time.monotonic() + 15
    while window.frame_index != 62 and time.monotonic() < deadline:
        settle(app, 0.02)
    if window.frame_index != 62:
        raise RuntimeError("La frame de référence n’a pas été chargée.")
    window.shell.stage(1)
    capture(window, "refonte-atelier.png")
    assert window.shell.metrics.isVisible()
    assert window.shell.metrics.geometry().bottom()<=window.centralWidget().height()
    window.shell.stage(2)
    capture(window, "refonte-reglages.png")
    window.shell.navigate("results")
    capture(window, "refonte-resultats.png")
    window.shell.navigate("sessions")
    capture(window, "refonte-sessions.png")
    window.shell.stage(1)
    window.resize(1100, 760)
    capture(window, "refonte-compacte.png")
    assert window.canvas.geometry().bottom() < window.timeline.geometry().top()
    assert window.timeline.geometry().bottom() < window.play.geometry().top()
    window.close()
    deadline = time.monotonic() + 15
    while window.isVisible() and time.monotonic() < deadline:
        settle(app, 0.02)
    print("Six écrans capturés ; vidéo et contrôles ne se chevauchent pas.")


if __name__ == "__main__":
    main()
