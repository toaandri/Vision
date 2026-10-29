from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from vision.benchmark.compare import compare_sessions, export_comparison
from vision.core.time import display_time
from vision.ui.tasks import TaskWorker


class BenchmarkDialog(QDialog):
    def __init__(self, database, sessions, parent=None):
        super().__init__(parent)
        self.database, self.rows, self.task = database, [], None
        self.setWindowTitle("Laboratoire de comparaison")
        self.resize(950, 600)
        layout = QVBoxLayout(self)
        heading = QLabel("Comparez deux configurations")
        heading.setObjectName("brand")
        layout.addWidget(heading)
        note = QLabel(
            "Analysez la même vidéo avec les mêmes règles. Changez le suivi ou les paramètres, "
            "puis comparez le débit, la mémoire et le comptage. Les versions et réglages "
            "complets sont conservés avec chaque session."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        form = QFormLayout()
        self.first, self.second = QComboBox(), QComboBox()
        for session in sessions:
            if session["status"] == "completed":
                caption = f"{display_time(session['created_at'])} · {Path(session['source']).name} · {session['id'][:8]}"
                self.first.addItem(caption, session["id"])
                self.second.addItem(caption, session["id"])
        if self.second.count() > 1:
            self.second.setCurrentIndex(1)
        form.addRow("Configuration A", self.first)
        form.addRow("Configuration B", self.second)
        self.use_expected = QCheckBox(
            "Utiliser un comptage manuel de référence (total des passages)"
        )
        form.addRow("", self.use_expected)
        self.expected = QSpinBox()
        self.expected.setRange(0, 10000000)
        form.addRow("Passages de référence", self.expected)
        layout.addLayout(form)
        self.compare = QPushButton("Comparer")
        self.compare.setObjectName("primary")
        self.compare.clicked.connect(self.calculate)
        layout.addWidget(self.compare)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            [
                "Suivi",
                "Images",
                "FPS moteur",
                "Latence ms",
                "Mémoire Mo",
                "Passages",
                "Erreur absolue",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)
        self.export = QPushButton("Exporter le tableau CSV")
        self.export.setEnabled(False)
        self.export.clicked.connect(self.save)
        layout.addWidget(self.export)

    def calculate(self):
        if self.first.currentData() == self.second.currentData():
            QMessageBox.warning(self, "Comparaison", "Choisissez deux sessions différentes.")
            return
        self.compare.setEnabled(False)
        expected = self.expected.value() if self.use_expected.isChecked() else None
        ids = [self.first.currentData(), self.second.currentData()]
        self.task = TaskWorker(lambda: compare_sessions(self.database, ids, expected))
        self.task.success.connect(self.display)
        self.task.error.connect(lambda error: QMessageBox.warning(self, "Comparaison", error))
        self.task.finished.connect(lambda: self.compare.setEnabled(True))
        self.task.start()

    def display(self, rows):
        self.rows = rows
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            values = [
                r["tracker"],
                r["frames"],
                f"{r['fps']:.2f}",
                f"{r['latency_ms']:.2f}",
                f"{r['memory_mb']:.1f}",
                r["counted"],
                r["absolute_error"],
            ]
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))
        self.export.setEnabled(True)

    def save(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter la comparaison", "comparaison.csv", "CSV (*.csv)"
        )
        if path:
            try:
                export_comparison(Path(path), self.rows)
            except Exception as exc:
                QMessageBox.warning(self, "Export", str(exc))

    def closeEvent(self, event):
        if self.task and self.task.isRunning():
            event.ignore()
        else:
            event.accept()
