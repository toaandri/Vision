import json
import time
from collections import deque
from pathlib import Path

import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from vision.analysis.overlay import KINDS, LABELS
from vision.core.models import AnalysisConfig, Project, SpatialRule
from vision.core.paths import DATA, DATABASE, DEFAULT_MODEL
from vision.core.time import display_time, local_now
from vision.storage.project import load_project, save_project
from vision.storage.repository import event_page, iter_rows, session_info, sessions
from vision.ui.benchmark_dialog import BenchmarkDialog
from vision.ui.canvas import VideoCanvas
from vision.ui.rule_dialog import RuleDialog
from vision.ui.tasks import ExportWorker, TaskWorker
from vision.ui.worker import VideoWorker


def label(text, name=None):
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    return widget


def button(text, callback, primary=False):
    widget = QPushButton(text)
    widget.clicked.connect(callback)
    if primary:
        widget.setObjectName("primary")
    return widget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vision · Atelier d’analyse vidéo")
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1500, screen.width() - 40), min(940, screen.height() - 70))
        self.setMinimumSize(1040, 650)
        self.worker = None
        self.export_worker = None
        self.tasks = []
        self.pending_action = None
        self.closing = False
        self.worker_status = ""
        self.source = ""
        self.project_path = None
        self.project_name = "Nouveau projet"
        self.rules = []
        self.session_id = None
        self._session_status = None
        self._last_error = None
        self.frame_index = 0
        self.video_meta = {}
        self.event_buffer = deque(maxlen=500)
        self.event_offset = 0
        self.session_list = []
        self.last_display = deque(maxlen=40)
        self._build()
        for shortcut, callback in [
            ("Ctrl+O", self.open_video),
            ("Ctrl+S", self.save_current_project),
            ("Space", self.toggle_pause),
            ("Right", self.next_frame),
            ("Left", self.previous_frame),
            ("F11", self.fullscreen),
        ]:
            QShortcut(QKeySequence(shortcut), self, activated=callback)
        self.set_busy(False)
        self.refresh_sessions()

    def _build(self):
        from vision.ui.layout import VisionShell

        self.shell = VisionShell(self)
        self.shell.build()

    def _sidebar(self):
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setMinimumWidth(245)
        frame.setMaximumWidth(340)
        layout = QVBoxLayout(frame)
        self.open_button = button("＋  Ouvrir une vidéo", self.open_video, True)
        layout.addWidget(self.open_button)
        self.source_label = label("Aucune source", "subtitle")
        self.source_label.setWordWrap(True)
        layout.addWidget(self.source_label)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)
        settings = QWidget()
        settings_layout = QVBoxLayout(settings)
        settings_layout.setContentsMargins(2, 8, 2, 8)
        settings_layout.addWidget(label("Détection des objets", "section"))
        self.model = QLineEdit(str(DEFAULT_MODEL) if DEFAULT_MODEL.is_file() else "")
        self.model.setPlaceholderText("Fichier de détection local")
        self.model.setToolTip("Modèle de détection .pt installé sur cet ordinateur")
        settings_layout.addWidget(self.model)
        self.model_button = button("Choisir un fichier", self.select_model)
        settings_layout.addWidget(self.model_button)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.confidence = QDoubleSpinBox()
        self.confidence.setRange(0.01, 1)
        self.confidence.setSingleStep(0.05)
        self.confidence.setValue(0.35)
        self.nms = QDoubleSpinBox()
        self.nms.setRange(0.01, 1)
        self.nms.setSingleStep(0.05)
        self.nms.setValue(0.45)
        self.image_size = QSpinBox()
        self.image_size.setRange(160, 1920)
        self.image_size.setSingleStep(32)
        self.image_size.setValue(640)
        form.addRow("Confiance minimale", self.confidence)
        form.addRow("Doublons (IoU)", self.nms)
        form.addRow("Taille de traitement", self.image_size)
        settings_layout.addLayout(form)
        settings_layout.addWidget(label("Classes à suivre", "section"))
        self.class_checks = {}
        for class_id, key in [
            (0, "person"),
            (2, "car"),
            (5, "bus"),
            (3, "motorcycle"),
            (1, "bicycle"),
        ]:
            check = QCheckBox(LABELS[key])
            check.setChecked(True)
            self.class_checks[class_id] = check
            settings_layout.addWidget(check)
        settings_layout.addWidget(label("Suivi des trajectoires", "section"))
        form2 = QFormLayout()
        form2.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.tracker = QComboBox()
        self.tracker.addItem("Kalman + association", "kalman")
        self.tracker.addItem("IoU · référence simple", "iou")
        self.max_age = QSpinBox()
        self.max_age.setRange(0, 600)
        self.max_age.setValue(15)
        self.min_hits = QSpinBox()
        self.min_hits.setRange(1, 50)
        self.min_hits.setValue(3)
        self.association = QDoubleSpinBox()
        self.association.setRange(0.01, 1)
        self.association.setSingleStep(0.05)
        self.association.setValue(0.2)
        form2.addRow("Méthode", self.tracker)
        form2.addRow("Perte tolérée (images)", self.max_age)
        form2.addRow("Confirmation (images)", self.min_hits)
        form2.addRow("Association minimale", self.association)
        settings_layout.addLayout(form2)
        settings_layout.addWidget(label("Traitement local · Processeur", "subtitle"))
        settings_layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(settings)
        tabs.addTab(scroll, "Paramètres")
        self.settings_widget = settings
        rules_widget = QWidget()
        rules_layout = QVBoxLayout(rules_widget)
        rules_layout.setContentsMargins(2, 8, 2, 8)
        self.line_button = button("＋  Ligne de comptage", lambda: self.draw_rule("line"))
        self.zone_button = button("＋  Zone de présence", lambda: self.draw_rule("zone"))
        rules_layout.addWidget(self.line_button)
        rules_layout.addWidget(self.zone_button)
        hint = label(
            "Dessinez dans la vidéo. Une zone se termine avec Entrée ou un clic droit.", "subtitle"
        )
        hint.setWordWrap(True)
        rules_layout.addWidget(hint)
        self.rule_list = QListWidget()
        self.rule_list.currentRowChanged.connect(self.select_rule)
        self.rule_list.itemDoubleClicked.connect(lambda _: self.edit_rule())
        rules_layout.addWidget(self.rule_list, 1)
        self.edit_rule_button = button("Configurer la règle", self.edit_rule)
        self.delete_rule_button = button("Supprimer", self.delete_rule)
        rules_layout.addWidget(self.edit_rule_button)
        rules_layout.addWidget(self.delete_rule_button)
        tabs.addTab(rules_widget, "Lignes & zones")
        self.rules_widget = rules_widget
        return frame

    def _workspace(self):
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 12, 12, 12)
        title = QHBoxLayout()
        title.addWidget(label("Atelier vidéo", "section"))
        title.addStretch()
        self.analyze = button("Lancer l’analyse", self.start_analysis, True)
        title.addWidget(self.analyze)
        layout.addLayout(title)
        self.info = label("Vidéo enregistrée · Résultats conservés sur cet ordinateur", "subtitle")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.canvas = VideoCanvas()
        self.canvas.geometry_created.connect(self.create_rule)
        self.canvas.geometry_edited.connect(self.update_geometry)
        self.canvas.hint.connect(self.notify)
        layout.addWidget(self.canvas, 1)
        self.hint_label = label(
            "Molette : zoom · Bouton central : déplacer · Échap : annuler le dessin", "subtitle"
        )
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)
        layers = QGridLayout()
        self.layer_checks = {}
        for index, (key, text) in enumerate(
            [
                ("boxes", "Boîtes"),
                ("labels", "Classes"),
                ("ids", "Identifiants"),
                ("trails", "Trajectoires"),
                ("rules", "Règles"),
            ]
        ):
            check = QCheckBox(text)
            check.setChecked(True)
            check.toggled.connect(lambda checked, k=key: self.toggle_layer(k, checked))
            layers.addWidget(check, index // 3, index % 3)
            self.layer_checks[key] = check
        layout.addLayout(layers)
        self.timeline = QSlider(Qt.Orientation.Horizontal)
        self.timeline.sliderReleased.connect(self.seek)
        layout.addWidget(self.timeline)
        controls = QHBoxLayout()
        self.play = button("Lecture", self.toggle_pause)
        self.previous = button("◀", self.previous_frame)
        self.previous.setToolTip("Image précédente (flèche gauche)")
        self.step = button("▶|", self.next_frame)
        self.step.setToolTip("Image suivante (flèche droite)")
        self.stop = button("Arrêter", self.stop_worker)
        for b in (self.play, self.previous, self.step, self.stop):
            controls.addWidget(b)
        controls.addStretch()
        self.position = label("00:00.00 · Image 0", "subtitle")
        controls.addWidget(self.position)
        layout.addLayout(controls)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        self.performance = label("Affichage — FPS · Moteur — FPS · Mémoire — Mo", "subtitle")
        layout.addWidget(self.performance)
        return frame

    def _results(self):
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setMinimumWidth(280)
        frame.setMaximumWidth(420)
        layout = QVBoxLayout(frame)
        layout.addWidget(label("Observations", "section"))
        self.class_summary = label("Les comptages apparaîtront pendant l’analyse.", "subtitle")
        self.class_summary.setWordWrap(True)
        layout.addWidget(self.class_summary)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)
        events_widget = QWidget()
        events_layout = QVBoxLayout(events_widget)
        events_layout.setContentsMargins(0, 8, 0, 0)
        self.event_filter = QLineEdit()
        self.event_filter.setPlaceholderText("Filtrer : règle, classe, événement…")
        self.filter_timer = QTimer(self)
        self.filter_timer.setSingleShot(True)
        self.filter_timer.setInterval(250)
        self.filter_timer.timeout.connect(self.load_event_page)
        self.event_filter.textChanged.connect(lambda _: self.filter_changed())
        events_layout.addWidget(self.event_filter)
        self.event_table = QTableWidget(0, 3)
        self.event_table.setHorizontalHeaderLabels(["Instant", "Événement", "Piste"])
        self.event_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.event_table.verticalHeader().hide()
        self.event_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.event_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.event_table.setAlternatingRowColors(True)
        self.event_table.cellDoubleClicked.connect(self.jump_event)
        events_layout.addWidget(self.event_table, 1)
        nav = QHBoxLayout()
        self.event_prev = button("Précédents", lambda: self.page_events(-500))
        self.event_next = button("Suivants", lambda: self.page_events(500))
        nav.addWidget(self.event_prev)
        nav.addWidget(self.event_next)
        events_layout.addLayout(nav)
        self.event_note = label("Double-cliquez pour retrouver l’instant vidéo.", "subtitle")
        self.event_note.setWordWrap(True)
        events_layout.addWidget(self.event_note)
        tabs.addTab(events_widget, "Événements")
        chart_widget = QWidget()
        chart_layout = QVBoxLayout(chart_widget)
        chart_layout.addWidget(label("Passages par seconde", "section"))
        pg.setConfigOptions(antialias=True)
        self.chart = pg.PlotWidget(background="w")
        self.chart.setLabel("bottom", "Temps vidéo", units="s")
        self.chart.setLabel("left", "Passages")
        self.chart.showGrid(x=True, y=True, alpha=0.12)
        self.chart_curve = self.chart.plot(
            [], [], pen=pg.mkPen("#0284c7", width=2), symbol="o", symbolSize=5
        )
        chart_layout.addWidget(self.chart, 1)
        tabs.addTab(chart_widget, "Activité")
        history = QWidget()
        history_layout = QVBoxLayout(history)
        history_layout.setContentsMargins(0, 8, 0, 0)
        self.history_list = QListWidget()
        history_layout.addWidget(self.history_list, 1)
        self.reopen_button = button("Revoir la session", self.reopen_session)
        self.reproduce_button = button("Reprendre ses paramètres", self.reproduce_session)
        history_layout.addWidget(self.reopen_button)
        history_layout.addWidget(self.reproduce_button)
        history_layout.addWidget(button("Actualiser", self.refresh_sessions))
        self.history_list.itemDoubleClicked.connect(lambda _: self.reopen_session())
        tabs.addTab(history, "Sessions")
        return frame

    def notify(self, text):
        self.statusBar().showMessage(text)

    def error(self, message):
        if not self.closing:
            self._last_error = message
            self.shell.refresh()
            QMessageBox.warning(self, "Vision", message)
            self.notify(message)

    def task(self, function, callback):
        worker = TaskWorker(function)
        self.tasks.append(worker)
        worker.success.connect(lambda result: callback(result) if not self.closing else None)
        worker.error.connect(self.error)
        worker.finished.connect(lambda: self.tasks.remove(worker) if worker in self.tasks else None)
        worker.start()
        return worker

    def analyzing(self):
        return bool(self.worker and self.worker.isRunning() and self.worker.config is not None)

    def set_busy(self, busy):
        analysis = bool(busy and self.worker and self.worker.config is not None)
        self.shell.busy_analysis = analysis
        if analysis and self.shell.current_page == "atelier":
            self.shell.stage(2)
        self.open_button.setEnabled(not analysis)
        self.load_button.setEnabled(not analysis)
        self.settings_widget.setEnabled(not analysis)
        self.rules_widget.setEnabled(not analysis)
        self.analyze.setEnabled(bool(self.source) and not analysis)
        self.timeline.setEnabled(busy and not analysis)
        self.step.setEnabled(busy and not analysis)
        self.previous.setEnabled(busy and not analysis)
        self.play.setEnabled(busy)
        self.stop.setEnabled(busy)
        self.export_button.setEnabled(bool(self.session_id) and not analysis)
        self.reopen_button.setEnabled(not analysis)
        self.reproduce_button.setEnabled(not analysis)
        self.canvas.setEnabled(not analysis)
        self.event_prev.setEnabled(not analysis)
        self.event_next.setEnabled(not analysis)
        self.canvas.empty_open.setEnabled(not analysis)
        self.shell.refresh()

    def config(self):
        classes = [k for k, v in self.class_checks.items() if v.isChecked()]
        if not classes:
            raise ValueError("Sélectionnez au moins une classe à analyser.")
        return AnalysisConfig(
            model_path=self.model.text(),
            confidence=self.confidence.value(),
            nms_iou=self.nms.value(),
            classes=classes,
            max_age=self.max_age.value(),
            min_hits=self.min_hits.value(),
            association_iou=self.association.value(),
            tracker=self.tracker.currentData(),
            image_size=self.image_size.value(),
        )

    def apply_config(self, config):
        self.model.setText(config.model_path)
        self.confidence.setValue(config.confidence)
        self.nms.setValue(config.nms_iou)
        self.image_size.setValue(config.image_size)
        self.max_age.setValue(config.max_age)
        self.min_hits.setValue(config.min_hits)
        self.association.setValue(config.association_iou)
        self.tracker.setCurrentIndex(max(0, self.tracker.findData(config.tracker)))
        for k, c in self.class_checks.items():
            c.setChecked(k in config.classes)

    def select_model(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Fichier de détection", str(DEFAULT_MODEL.parent), "Modèles (*.pt)"
        )
        if path:
            self.model.setText(path)

    def open_video(self):
        if self.analyzing():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir une vidéo", "", "Vidéos (*.mp4 *.avi *.mkv *.mov *.webm)"
        )
        if path:
            self.load_video(path)

    def load_video(self, path):
        def action():
            self.canvas.cancel_drawing()
            self._session_status = None
            self.video_meta = {}
            self.source = str(Path(path).resolve())
            self.source_label.setText(Path(path).name)
            self.source_label.setToolTip(self.source)
            self.project_name = Path(path).stem
            self.project_label.setText(self.project_name + " · non enregistré")
            self.rules = []
            self.refresh_rules()
            self.session_id = None
            self.reset_results()
            self.shell.stage(0)
            self._start_worker()

        self.switch(action)

    def switch(self, action):
        if self.worker and self.worker.isRunning():
            self.pending_action = action
            self.stop_worker()
        else:
            action()

    def start_analysis(self):
        if not self.source or self.analyzing():
            return
        try:
            config = self.config()
            if not Path(config.model_path).is_file():
                raise ValueError("Choisissez un fichier de détection existant.")
            rules = [SpatialRule.model_validate(r.model_dump()) for r in self.rules]
        except Exception as exc:
            self.error(str(exc))
            return

        def action():
            self.session_id = None
            self._session_status = None
            self.reset_results()
            self.canvas.cancel_drawing()
            self.shell.stage(2)
            self._start_worker(config=config, rules=rules)

        self.switch(action)

    def _start_worker(self, config=None, rules=None, replay=None, index=0):
        self._last_error = None
        if config is None:
            self.canvas.clear_frame()
        worker = VideoWorker(self.source, config, rules or self.rules, playback_session=replay)
        self.worker = worker
        self.worker_status = ""
        worker.packet.connect(self.show_packet)
        worker.info.connect(self.show_metadata)
        worker.error.connect(self.error)
        worker.session_created.connect(self.set_session)
        worker.completed.connect(lambda status: setattr(self, "worker_status", status))
        worker.finished.connect(lambda: self.worker_finished(worker))
        if index:
            worker.seek(index)
        self.last_display.clear()
        self.set_busy(True)
        self.notify("Chargement et préparation…" if config else "Chargement de la vidéo…")
        worker.start()

    def set_session(self, session_id):
        self.session_id = session_id
        self._session_status = "running"
        self.shell.refresh()

    def worker_finished(self, worker):
        if worker is not self.worker:
            return
        if worker.config is not None:
            self._session_status = self.worker_status
        self.set_busy(False)
        if self.closing:
            QTimer.singleShot(0, self.close)
            return
        if self.pending_action:
            action, self.pending_action = self.pending_action, None
            action()
            return
        self.notify(
            {
                "completed": "Analyse terminée · Résultats enregistrés",
                "cancelled": "Traitement arrêté · Résultats partiels conservés",
                "failed": "Traitement interrompu par une erreur",
            }.get(self.worker_status, "Prêt")
        )
        if worker.config is not None:
            self.refresh_sessions()
            if self.session_id:
                sid = self.session_id
                self.task(lambda: session_info(DATABASE, sid), self.display_session_info)

    def stop_worker(self):
        if self.worker:
            self.worker.stop_requested.set()
            self.worker.acknowledged.set()
            self.notify("Arrêt après l’image en cours…")

    def toggle_pause(self):
        if self.worker and self.worker.isRunning():
            if self.worker.paused.is_set():
                self.worker.paused.clear()
                self.play.setText("Pause")
            else:
                self.worker.paused.set()
                self.play.setText("Lecture")
        elif self.source and not self.analyzing():
            self._start_worker(replay=self.session_id, index=self.frame_index)

    def seek(self):
        if self.worker and not self.analyzing():
            self.worker.seek(self.timeline.value())

    def next_frame(self):
        self.seek_to(self.frame_index + 1)

    def previous_frame(self):
        self.seek_to(max(0, self.frame_index - 1))

    def seek_to(self, index):
        if self.analyzing() or not self.source:
            return
        if self.worker and self.worker.isRunning():
            self.worker.paused.set()
            self.worker.seek(index)
        else:
            self._start_worker(replay=self.session_id, index=index)
        self.play.setText("Lecture")

    def show_metadata(self, meta):
        self.video_meta = meta
        self.source_details.setText(
            f"{meta['width']} × {meta['height']}\n"
            f"{meta['duration']:.1f} secondes · {meta['fps']:.2f} FPS\n"
            f"Format {meta['codec']}"
        )
        self.info.setText(
            f"{meta['width']} × {meta['height']} · {meta['fps']:.2f} FPS source · "
            f"{meta['duration']:.1f} s · {meta['codec']}"
        )
        self.timeline.setRange(0, max(0, meta["count"] - 1))
        self.progress.setRange(0, max(1, meta["count"]))
        self.play.setText("Pause" if self.analyzing() else "Lecture")
        self.shell.refresh()

    def show_packet(self, packet):
        self.frame_index = packet["frame"]
        self.canvas.set_frame(packet["image"], packet["points"], self.frame_index)
        if not self.timeline.isSliderDown():
            self.timeline.setValue(self.frame_index)
        seconds = packet["timestamp"]
        self.position.setText(
            f"{int(seconds) // 60:02}:{seconds % 60:05.2f} · Image {self.frame_index}"
        )
        self.progress.setValue(self.frame_index + 1)
        now = time.perf_counter()
        if self.last_display and now - self.last_display[-1] > 1:
            self.last_display.clear()
        self.last_display.append(now)
        display_fps = (
            (len(self.last_display) - 1) / (now - self.last_display[0])
            if len(self.last_display) > 1
            else 0
        )
        if self.analyzing():
            self.performance.setText(
                f"Affichage {display_fps:.1f} FPS · Moteur {packet['fps']:.1f} FPS · "
                f"Mémoire {packet['memory_mb']:.0f} Mo"
            )
        else:
            self.performance.setText(
                f"Lecture {display_fps:.1f} FPS · Mémoire {packet['memory_mb']:.0f} Mo"
            )
        if self.analyzing():
            for k in ("tracks", "active"):
                self.metric_values[k].setText(str(packet[k]))
            for k in ("crossing", "zone_dwell"):
                self.metric_values[k].setText(str(packet["counts"].get(k, 0)))
            self.metric_values["fps"].setText(f"{packet['fps']:.1f}")
            self.class_summary.setText(
                " · ".join(f"{LABELS.get(k, k)} : {v}" for k, v in packet["classes"].items())
                or "En attente de trajectoires confirmées…"
            )
            if packet["events"]:
                self.event_buffer.extend(packet["events"])
                self.render_events()
        else:
            self.metric_values["active"].setText(str(packet["active"]))
            self.notify(
                "Lecture en pause · Sélectionnez une règle pour modifier ses sommets."
                if self.worker and self.worker.paused.is_set()
                else "Lecture de la vidéo"
            )
        if self.worker:
            self.worker.acknowledged.set()
        self.shell.refresh()

    def reset_results(self):
        self.event_buffer.clear()
        self.event_offset = 0
        self.canvas.history.clear()
        for k, v in self.metric_values.items():
            v.setText("—" if k == "fps" else "0")
        self.render_events()
        self.chart_curve.setData([], [])
        self.class_summary.setText("Les comptages apparaîtront pendant l’analyse.")

    def toggle_layer(self, key, checked):
        self.canvas.layers[key] = checked
        self.canvas.update()

    def draw_rule(self, kind):
        if not self.analyzing():
            if self.worker:
                self.worker.paused.set()
                self.play.setText("Lecture")
            self.canvas.begin_drawing(kind)

    def create_rule(self, kind, points):
        try:
            rule = SpatialRule(
                name=f"{'Ligne' if kind == 'line' else 'Zone'} {len(self.rules) + 1}",
                kind=kind,
                points=points,
            )
            dialog = RuleDialog(rule, self)
            if dialog.exec():
                self.rules.append(dialog.value())
                self.refresh_rules()
                self.rule_list.setCurrentRow(len(self.rules) - 1)
                self.notify("Règle créée · Relancez une analyse pour appliquer les règles.")
        except Exception as exc:
            self.error(str(exc))

    def refresh_rules(self):
        current = self.rule_list.currentRow()
        self.rule_list.clear()
        for r in self.rules:
            suffix = " · inactive" if not r.enabled else ""
            item = QListWidgetItem(f"{'Ligne' if r.kind == 'line' else 'Zone'} · {r.name}{suffix}")
            item.setToolTip(
                f"{LABELS.get(r.target, r.target)} · {r.dwell_seconds:g} s"
                if r.kind == "zone"
                else f"{LABELS.get(r.target, r.target)} · {r.direction}"
            )
            self.rule_list.addItem(item)
        self.canvas.rules = self.rules
        if self.rules:
            self.rule_list.setCurrentRow(min(max(0, current), len(self.rules) - 1))
        self.canvas.update()
        self.shell.refresh()

    def select_rule(self, index):
        self.canvas.selected = self.rules[index].id if 0 <= index < len(self.rules) else None
        self.canvas.update()

    def edit_rule(self):
        index = self.rule_list.currentRow()
        if self.analyzing() or not 0 <= index < len(self.rules):
            return
        dialog = RuleDialog(self.rules[index], self)
        if dialog.exec():
            try:
                self.rules[index] = dialog.value()
                self.refresh_rules()
            except Exception as exc:
                self.error(str(exc))

    def delete_rule(self):
        index = self.rule_list.currentRow()
        if not self.analyzing() and 0 <= index < len(self.rules):
            self.rules.pop(index)
            self.refresh_rules()

    def update_geometry(self, rule_id, points):
        if self.analyzing():
            return
        try:
            for i, r in enumerate(self.rules):
                if r.id == rule_id:
                    self.rules[i] = SpatialRule.model_validate({**r.model_dump(), "points": points})
                    break
            self.refresh_rules()
        except Exception as exc:
            self.error(str(exc))

    def project(self):
        return Project(
            name=self.project_name,
            source_path=self.source,
            config=self.config(),
            rules=[r.model_dump() for r in self.rules],
            lines=[r.model_dump() for r in self.rules if r.kind == "line"],
            zones=[r.model_dump() for r in self.rules if r.kind == "zone"],
        )

    def save_current_project(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer le projet",
            str(self.project_path or Path(self.project_name + ".vision.json")),
            "Projet Vision (*.vision.json)",
        )
        if path:
            try:
                save_project(self.project(), Path(path))
                self.project_path = Path(path)
                self.project_label.setText(self.project_name + " · enregistré")
                self.notify("Projet enregistré avec ses règles et paramètres.")
            except Exception as exc:
                self.error(str(exc))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir un projet", "", "Projet Vision (*.json)"
        )
        if path:
            try:
                project = load_project(Path(path))
                rules = [SpatialRule.model_validate(r) for r in project.rules]
                source = Path(project.source_path)
                if not source.is_absolute():
                    source = Path(path).parent / source
                if not source.is_file():
                    raise ValueError(
                        "La vidéo du projet est introuvable. Rétablissez son chemin avant de l’ouvrir."
                    )
                model_path = Path(project.config.model_path)
                if project.config.model_path and not model_path.is_absolute():
                    project.config.model_path = str((Path(path).parent / model_path).resolve())

                def action():
                    self.source = str(source.resolve())
                    self.project_name, self.project_path = project.name, Path(path)
                    self.project_label.setText(project.name + " · enregistré")
                    self.source_label.setText(source.name)
                    self.apply_config(project.config)
                    self.rules = rules
                    self.refresh_rules()
                    self.session_id = None
                    self._session_status = None
                    self.reset_results()
                    self.shell.stage(0)
                    self._start_worker()

                self.switch(action)
            except Exception as exc:
                self.error(str(exc))

    def filter_changed(self):
        self.event_offset = 0
        if self.analyzing():
            self.render_events()
        else:
            self.filter_timer.start()

    def render_events(self):
        text = self.event_filter.text().lower()
        rows = [
            e
            for e in self.event_buffer
            if text
            in (
                " ".join(str(v) for v in e.values())
                + " "
                + KINDS.get(e["kind"], "")
                + " "
                + LABELS.get(e["label"], "")
            ).lower()
        ]
        self.event_table.setRowCount(len(rows))
        for i, e in enumerate(rows):
            direction = {"negative_to_positive": "A → B", "positive_to_negative": "B → A"}.get(
                e.get("direction", ""), ""
            )
            captions = [
                f"{e['timestamp']:.2f} s",
                KINDS.get(e["kind"], e["kind"]) + ("  " + direction if direction else ""),
                e["rule_name"],
                LABELS.get(e["label"], e["label"]),
                f"#{e['track_id']}",
            ]
            tooltip = f"{e['rule_name']} · {LABELS.get(e['label'], e['label'])} · {direction}\nDurée : {e.get('duration', 0):.2f} s"
            for j, caption in enumerate(captions):
                item = QTableWidgetItem(caption)
                item.setData(Qt.ItemDataRole.UserRole, e["frame"])
                item.setToolTip(tooltip)
                self.event_table.setItem(i, j, item)
        self.event_note.setText(
            f"{len(rows)} événement(s) affiché(s) · Double-clic : revoir l’instant."
        )
        if self.analyzing() and rows:
            self.event_table.scrollToBottom()
        self.shell.refresh()

    def load_event_page(self):
        if not self.session_id or self.analyzing():
            self.render_events()
            return
        sid, offset, text = self.session_id, self.event_offset, self.event_filter.text().strip()

        def query():
            return sid, event_page(DATABASE, sid, offset, text)

        def display(result):
            if (
                self.session_id == result[0]
                and self.event_offset == offset
                and self.event_filter.text().strip() == text
                and not self.analyzing()
            ):
                self.event_buffer = deque(result[1], maxlen=500)
                # Le filtrage SQL a déjà été appliqué ; le filtre local reprend les libellés.
                self.render_events()
                self.event_prev.setEnabled(offset > 0)
                self.event_next.setEnabled(len(result[1]) == 500)

        self.task(query, display)

    def page_events(self, delta):
        self.event_offset = max(0, self.event_offset + delta)
        self.load_event_page()

    def jump_event(self, row, column):
        item = self.event_table.item(row, 0)
        if item and not self.analyzing():
            self.shell.navigate("atelier")
            self.seek_to(item.data(Qt.ItemDataRole.UserRole))

    def refresh_sessions(self):
        self.task(lambda: sessions(DATABASE), self.display_sessions)

    def display_sessions(self, result):
        self.session_list = result
        self.history_list.clear()
        for s in result:
            status = {
                "completed": "Terminée",
                "cancelled": "Partielle",
                "failed": "Erreur",
                "running": "En cours",
            }.get(s["status"], s["status"])
            config = json.loads(s["config"])
            tracker = "Suivi Kalman" if config.get("tracker", "kalman") == "kalman" else "Suivi IoU"
            item = QListWidgetItem(
                f"{Path(s['source']).name} · {tracker}\n"
                f"{display_time(s['created_at'])} · {status} · {s['id'][:8]}"
            )
            item.setToolTip(
                f"Session {s['id']}\nConfiance : {config.get('confidence', 0.35):g}\n"
                f"Taille de traitement : {config.get('image_size', 640)}"
            )
            item.setData(Qt.ItemDataRole.UserRole, s["id"])
            self.history_list.addItem(item)
        if result:
            self.history_list.setCurrentRow(0)
        self.shell.refresh()

    def selected_session(self):
        item = self.history_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def reopen_session(self):
        sid = self.selected_session()
        if sid and not self.analyzing():
            self.task(
                lambda: session_info(DATABASE, sid), lambda info: self.load_session(info, False)
            )

    def reproduce_session(self):
        sid = self.selected_session()
        if sid and not self.analyzing():
            self.task(
                lambda: session_info(DATABASE, sid), lambda info: self.load_session(info, True)
            )

    def load_session(self, info, reproduce):
        if not Path(info["source"]).is_file():
            self.error("La vidéo source de cette session est introuvable.")
            return

        def action():
            self.source = info["source"]
            self.source_label.setText(Path(self.source).name)
            self.project_name = Path(self.source).stem
            self.project_label.setText(self.project_name + " · session " + info["id"][:8])
            self.rules = [SpatialRule.model_validate(r) for r in info["details"].get("rules", [])]
            self.apply_config(AnalysisConfig.model_validate(info["config"]))
            self.refresh_rules()
            self.session_id = None if reproduce else info["id"]
            self.reset_results()
            if not reproduce:
                self.display_session_info(info)
            self._start_worker(replay=None if reproduce else info["id"])
            self.load_event_page()
            self.shell.stage(2 if reproduce else 3)

        self.switch(action)

    def display_session_info(self, info):
        if self.session_id != info["id"]:
            return
        self._session_status = info["status"]
        self.metric_values["tracks"].setText(str(info["metrics"]["tracks"]))
        self.metric_values["fps"].setText(f"{info['metrics']['fps']:.1f}")
        for kind in ("crossing", "zone_dwell"):
            self.metric_values[kind].setText(
                str(sum(c["count"] for c in info["counts"] if c["kind"] == kind))
            )
        self.class_summary.setText(
            " · ".join(
                f"{LABELS.get(k, k)} : {v}" for k, v in info["details"].get("classes", {}).items()
            )
            or "Session sans trajectoire confirmée."
        )
        self.export_button.setEnabled(not self.analyzing())
        self.shell.refresh()
        self.load_event_page()
        sid = info["id"]

        def chart_data():
            counts = {}
            for row in iter_rows(DATABASE, sid, "events"):
                event = json.loads(row["data"])
                if event["kind"] == "crossing":
                    second = int(event["timestamp"])
                    counts[second] = counts.get(second, 0) + 1
            if not counts:
                return [], []
            # Limiter à 1000 points à l'écran, conserver tous les événements en base.
            bucket = max(1, (max(counts) + 1) // 1000)
            bins = {}
            for second, value in counts.items():
                group = second // bucket * bucket
                bins[group] = bins.get(group, 0) + value
            keys = sorted(bins)
            return keys, [bins[k] for k in keys]

        self.task(
            chart_data,
            lambda data: self.chart_curve.setData(*data) if self.session_id == sid else None,
        )

    def export_results(self):
        if (
            not self.session_id
            or self.analyzing()
            or (self.export_worker and self.export_worker.isRunning())
        ):
            return
        choice = QMessageBox(self)
        choice.setWindowTitle("Exporter les résultats")
        choice.setText("Choisissez le contenu de l’export")
        choice.setInformativeText(
            "CSV, JSON et rapport PDF sont inclus. La vidéo annotée est exportée sans piste audio. "
            "Une session arrêtée produit des résultats partiels identifiés."
        )
        full = choice.addButton("Inclure la vidéo", QMessageBox.ButtonRole.AcceptRole)
        data = choice.addButton("Données et rapport", QMessageBox.ButtonRole.AcceptRole)
        choice.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
        choice.exec()
        if choice.clickedButton() not in (full, data):
            return
        folder = QFileDialog.getExistingDirectory(self, "Dossier de destination")
        if not folder:
            return
        name = local_now().strftime("vision-%Y%m%d-%H%M%S-") + self.session_id[:8]
        self.export_worker = ExportWorker(
            DATABASE, self.session_id, Path(folder) / name, choice.clickedButton() == full
        )
        self.export_button.setEnabled(False)
        self.export_worker.progress.connect(
            lambda i, n: self.notify(f"Export vidéo : {i} / {n} images")
        )
        self.export_worker.error.connect(self.error)
        self.export_worker.success.connect(lambda path: self.notify("Export terminé : " + path))
        self.export_worker.finished.connect(
            lambda: self.export_button.setEnabled(bool(self.session_id) and not self.analyzing())
        )
        self.notify("Création des CSV, JSON et du rapport…")
        self.export_worker.start()

    def open_benchmark(self):
        dialog = BenchmarkDialog(DATABASE, self.session_list, self)
        dialog.exec()

    def fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def closeEvent(self, event):
        self.closing = True
        self.pending_action = None
        self.canvas.cancel_drawing()
        active = self.worker and self.worker.isRunning()
        exporting = self.export_worker and self.export_worker.isRunning()
        if active:
            self.stop_worker()
        if exporting:
            self.export_worker.cancelled.set()
        if active or exporting or any(t.isRunning() for t in self.tasks):
            event.ignore()
            QTimer.singleShot(100, self.close)
            return
        try:
            if self.source:
                DATA.mkdir(parents=True, exist_ok=True)
                save_project(self.project(), DATA / "autosave.vision.json")
        except Exception:
            pass
        event.accept()
