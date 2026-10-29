import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from vision.core.paths import DATA
from vision.ui.theme import apply_theme
from vision.ui.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Vision")
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "ui" / "assets" / "vision.svg")))
    apply_theme(app)
    DATA.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        DATA / "vision.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler])

    def exception_handler(kind, value, traceback):
        logging.getLogger("vision").error(
            "Erreur de l’application", exc_info=(kind, value, traceback)
        )
        QMessageBox.critical(
            None,
            "Vision",
            "Une erreur est survenue. Consultez le journal local dans data/vision.log.",
        )

    sys.excepthook = exception_handler
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
