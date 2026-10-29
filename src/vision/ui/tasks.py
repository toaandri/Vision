from threading import Event

from PySide6.QtCore import QThread, Signal

from vision.exports.bundle import export_bundle


class ExportWorker(QThread):
    error = Signal(str)
    success = Signal(str)
    progress = Signal(int, int)

    def __init__(self, database, session_id, folder, video=False):
        super().__init__()
        self.args = database, session_id, folder, video
        self.cancelled = Event()

    def run(self):
        try:
            result = export_bundle(
                *self.args, progress=self.progress.emit, cancelled=self.cancelled
            )
            self.success.emit(str(result))
        except Exception as exc:
            self.error.emit(str(exc))


class TaskWorker(QThread):
    success = Signal(object)
    error = Signal(str)

    def __init__(self, function):
        super().__init__()
        self.function = function

    def run(self):
        try:
            self.success.emit(self.function())
        except Exception as exc:
            self.error.emit(str(exc))
