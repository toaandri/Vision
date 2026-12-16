from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from vision.ui.surfaces import (
    ElidedLabel,
    NavigationButton,
    WorkspaceBackground,
    divider,
    icon,
    panel,
    property_value,
    text_value,
)


def text(value, name="subtitle", wrap=False):
    widget = QLabel(value)
    widget.setObjectName(name)
    widget.setWordWrap(wrap)
    return widget


def action(caption, callback, icon_name=None, name=None):
    widget = NavigationButton(caption) if name == "navButton" else QPushButton(caption)
    widget.clicked.connect(callback)
    if name:
        widget.setObjectName(name)
    if icon_name:
        widget.setIcon(icon(icon_name))
        widget.setIconSize(QSize(18, 18))
    return widget


def settings_page(owner):
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(3, 12, 3, 12)
    layout.setSpacing(12)
    layout.addWidget(text("Réglages de l’analyse", "section"))
    layout.addWidget(
        text("Commencez avec les valeurs standard. Vous pourrez les comparer ensuite.", wrap=True)
    )
    owner.profile = QComboBox()
    owner.profile.setToolTip(
        "Le profil règle la confiance et la résolution. Les paramètres de suivi restent indépendants."
    )
    for title in ("Standard", "Rapide", "Détaillé", "Personnalisé"):
        owner.profile.addItem(title)
    form = QFormLayout()
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    form.addRow("Profil de traitement", owner.profile)
    form.addRow("Confiance minimale", owner.confidence)
    owner.confidence.setToolTip(
        "Un seuil élevé réduit les détections incertaines. Un seuil bas conserve davantage d’objets."
    )
    layout.addLayout(form)
    layout.addWidget(text("Objets à suivre", "section"))
    classes = QGridLayout()
    for i, check in enumerate(owner.class_checks.values()):
        classes.addWidget(check, i // 2, i % 2)
    layout.addLayout(classes)
    owner.detector_summary = ElidedLabel()
    owner.detector_summary.setObjectName("subtitle")
    layout.addWidget(owner.detector_summary)
    owner.advanced_toggle = action("Réglages avancés", lambda: None, "chevron-down", "disclosure")
    owner.advanced_toggle.setCheckable(True)
    layout.addWidget(owner.advanced_toggle)
    owner.advanced_panel = QWidget()
    advanced = QVBoxLayout(owner.advanced_panel)
    advanced.setContentsMargins(0, 2, 0, 0)
    advanced.addWidget(text("Fichier de détection", "section"))
    advanced.addWidget(owner.model)
    owner.model_button.setText("Choisir un autre fichier")
    advanced.addWidget(owner.model_button)
    advanced.addWidget(text("Détection et suivi", "section"))
    technical = QFormLayout()
    technical.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    for title, widget in [
        ("Seuil des doublons", owner.nms),
        ("Taille de traitement", owner.image_size),
        ("Méthode de suivi", owner.tracker),
        ("Perte tolérée (images)", owner.max_age),
        ("Confirmation (images)", owner.min_hits),
        ("Seuil d’association", owner.association),
    ]:
        technical.addRow(title, widget)
    advanced.addLayout(technical)
    advanced.addWidget(text("Exécution locale sur le processeur.", wrap=True))
    layout.addWidget(owner.advanced_panel)
    owner.advanced_panel.hide()

    def disclose(checked):
        owner.advanced_panel.setVisible(checked)
        owner.advanced_toggle.setIcon(icon("chevron-up" if checked else "chevron-down"))
        owner.advanced_toggle.setText(
            "Masquer les réglages avancés" if checked else "Réglages avancés"
        )

    owner.advanced_toggle.toggled.connect(disclose)
    layout.addStretch()
    owner.settings_widget = page
    owner._applying_profile = False
    profiles = [(0.35, 640), (0.4, 416), (0.3, 960)]

    def synchronize(*_):
        if not owner._applying_profile:
            current = (round(owner.confidence.value(), 2), owner.image_size.value())
            index = profiles.index(current) if current in profiles else 3
            owner.profile.blockSignals(True)
            owner.profile.setCurrentIndex(index)
            owner.profile.blockSignals(False)

    def apply(index):
        if index < 3:
            owner._applying_profile = True
            confidence, size = profiles[index]
            owner.confidence.setValue(confidence)
            owner.image_size.setValue(size)
            owner._applying_profile = False
            owner.notify("Profil " + owner.profile.currentText() + " appliqué.")

    owner.profile.currentIndexChanged.connect(apply)
    owner.confidence.valueChanged.connect(synchronize)
    owner.image_size.valueChanged.connect(synchronize)

    def detector(*_):
        file = Path(owner.model.text())
        owner.detector_summary.setText(
            "Fichier installé : " + file.name
            if file.is_file()
            else "Choisissez un fichier dans les réglages avancés."
        )
        if hasattr(owner, "sessions_empty"):
            owner.shell.refresh()

    owner.model.textChanged.connect(detector)
    detector()
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidget(page)
    return scroll


def source_page(owner):
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(3, 12, 3, 12)
    layout.setSpacing(14)
    layout.addWidget(text("Votre vidéo", "section"))
    source = QFrame()
    source.setObjectName("sourceCard")
    body = QVBoxLayout(source)
    body.setContentsMargins(14, 14, 14, 14)
    glyph = QLabel()
    glyph.setPixmap(icon("film").pixmap(32, 32))
    body.addWidget(glyph)
    owner.source_label.setObjectName("section")
    owner.source_label.setWordWrap(True)
    body.addWidget(owner.source_label)
    owner.source_details = text("Aucun fichier sélectionné.", "subtitle", True)
    body.addWidget(owner.source_details)
    layout.addWidget(source)
    owner.open_button.setObjectName("secondary")
    owner.open_button.setIcon(icon("folder"))
    owner.open_button.setText("Parcourir les fichiers")
    layout.addWidget(owner.open_button)
    owner.source_next = action(
        "Préparer les règles", lambda: owner.shell.stage(1), "line", "primary"
    )
    layout.addWidget(owner.source_next)
    layout.addWidget(
        text("MP4, MOV, AVI, MKV et WebM. Le traitement reste sur cet ordinateur.", wrap=True)
    )
    layout.addStretch()
    layout.addWidget(
        text("Une analyse peut être lancée sans règle pour observer les trajectoires.", wrap=True)
    )
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidget(page)
    return scroll


class VisionShell:
    def __init__(self, owner):
        self.owner = owner
        self.current_page = "atelier"
        self.current_stage = 0
        self.busy_analysis = False

    def build(self):
        owner = self.owner
        legacy = owner._sidebar()
        rules = owner.rules_widget
        rules.setParent(None)
        workspace = owner._workspace()
        results = owner._results()
        result_tabs = results.findChild(QTabWidget)
        history = result_tabs.widget(2)
        result_tabs.removeTab(2)
        history.setParent(None)
        self.result_tabs = result_tabs
        self.workspace = workspace
        panel(workspace, "viewerPanel")
        workspace.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        title_layout = workspace.layout().itemAt(0).layout()
        title_layout.itemAt(0).widget().setText("Aperçu vidéo")
        owner.analyze.setText("Analyser la vidéo")
        owner.analyze.setIcon(icon("play"))
        owner.viewer_badge = text("Aucune vidéo", "statusBadge")
        title_layout.insertWidget(2, owner.viewer_badge)
        owner.info.setText("La vidéo apparaîtra ici après son ouverture.")
        toolbar = QHBoxLayout()
        toolbar.addWidget(text("Dessiner", "subtitle"))
        owner.viewer_line = action("Ligne", lambda: self.draw("line"), "line", "compact")
        owner.viewer_zone = action("Zone", lambda: self.draw("zone"), "zone", "compact")
        owner.finish_zone = action("Terminer la zone", self.finish_zone, "confirm", "compact")
        owner.cancel_shape = action("Annuler", self.cancel_shape, None, "compact")
        for widget in (owner.viewer_line, owner.viewer_zone, owner.finish_zone, owner.cancel_shape):
            toolbar.addWidget(widget)
        toolbar.addStretch()
        owner.fit_view = action("Recentrer", self.fit_view, "fit", "compact")
        toolbar.addWidget(owner.fit_view)
        workspace.layout().insertLayout(2, toolbar)
        owner.finish_zone.hide()
        owner.cancel_shape.hide()
        owner.canvas.open_requested.connect(owner.open_video)
        owner.canvas.file_dropped.connect(owner.load_video)
        owner.canvas.mode_changed.connect(lambda _: self.refresh())
        owner.canvas.geometry_progress.connect(lambda _: self.refresh())
        owner.canvas.hint.connect(owner.hint_label.setText)
        owner.previous.setText("")
        owner.previous.setIcon(icon("previous"))
        owner.step.setText("")
        owner.step.setIcon(icon("next"))
        owner.stop.setIcon(icon("stop"))
        owner.stop.setObjectName("danger")
        owner.play.setIcon(icon("play"))
        for widget in (owner.previous, owner.step):
            widget.setFixedWidth(38)
        owner.hint_label.setText("Molette pour zoomer. Bouton central pour déplacer l’image.")
        owner.canvas.setMinimumHeight(150)
        owner.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        workspace.layout().setSpacing(7)
        owner.hint_label.hide()
        layers = workspace.layout().takeAt(5).layout()
        layers.setParent(None)
        layer_panel = QWidget()
        layer_panel.setLayout(layers)
        layer_panel.setContentsMargins(14, 10, 14, 10)
        owner.layers_menu = QMenu(owner)
        layer_action = QWidgetAction(owner.layers_menu)
        layer_action.setDefaultWidget(layer_panel)
        owner.layers_menu.addAction(layer_action)
        owner.layer_button = action("Affichage", lambda: None, "layers", "compact")
        owner.layer_button.setMenu(owner.layers_menu)
        toolbar.insertWidget(3, owner.layer_button)
        workspace.layout().removeWidget(owner.performance)
        owner.statusBar().addPermanentWidget(owner.performance)
        owner.performance.setObjectName("subtitle")
        owner.progress.setFixedHeight(5)
        root = WorkspaceBackground()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(14, 14, 14, 10)
        root_layout.setSpacing(22)
        rail = QFrame()
        rail.setObjectName("nav")
        rail.setFixedWidth(182)
        nav = QVBoxLayout(rail)
        nav.setContentsMargins(13, 23, 13, 18)
        nav.setSpacing(8)
        brand = QHBoxLayout()
        symbol = QLabel()
        symbol.setPixmap(icon("vision").pixmap(32, 32))
        brand.addWidget(symbol)
        brand.addWidget(text("Vision", "navBrand"))
        brand.addStretch()
        nav.addLayout(brand)
        nav.addWidget(text("Atelier d’analyse vidéo", "navCaption"))
        nav.addSpacing(30)
        self.nav_group = QButtonGroup(root)
        self.nav_buttons = {}
        for key, caption, name in [
            ("atelier", "Atelier vidéo", "film"),
            ("results", "Résultats", "chart"),
            ("sessions", "Sessions", "history"),
        ]:
            b = action(caption, lambda _, k=key: self.navigate(k), name, "navButton")
            b.setCheckable(True)
            b.setIconSize(QSize(20, 20))
            nav.addWidget(b)
            self.nav_group.addButton(b)
            self.nav_buttons[key] = b
        self.nav_buttons["atelier"].setChecked(True)
        nav.addSpacing(16)
        owner.benchmark_button = action("Laboratoire", owner.open_benchmark, "compare", "navFooter")
        nav.addWidget(owner.benchmark_button)
        nav.addStretch()
        nav.addWidget(
            text("Une vidéo, des règles,\ndes observations vérifiables.", "navHelp", True)
        )
        nav.addSpacing(6)
        nav.addWidget(action("Guide rapide", self.help, "help", "navFooter"))
        nav.addSpacing(12)
        nav.addWidget(text("●  Traitement local", "localBadge"))
        root_layout.addWidget(rail)
        content = QVBoxLayout()
        content.setContentsMargins(0, 2, 0, 3)
        content.setSpacing(12)
        header = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(4)
        owner.breadcrumb = text("Projet / Atelier vidéo", "breadcrumb")
        owner.page_title = text("Atelier vidéo", "pageTitle")
        heading.addWidget(owner.breadcrumb)
        heading.addWidget(owner.page_title)
        header.addLayout(heading, 1)
        owner.project_label = ElidedLabel("Nouveau projet")
        owner.project_label.setObjectName("subtitle")
        owner.project_label.setMaximumWidth(225)
        header.addWidget(owner.project_label)
        owner.load_button = action("Ouvrir projet", owner.open_project, "folder")
        owner.save_button = action("Enregistrer", owner.save_current_project, "save")
        owner.export_button = action("Exporter", owner.export_results, "export", "primary")
        for widget in (owner.load_button, owner.save_button, owner.export_button):
            header.addWidget(widget)
        content.addLayout(header)
        self.stepper = QWidget()
        stages = QHBoxLayout(self.stepper)
        stages.setContentsMargins(0, 3, 0, 3)
        stages.setSpacing(9)
        self.step_group = QButtonGroup(root)
        self.step_buttons = []
        for i, caption in enumerate(("Source", "Préparation", "Analyse", "Résultats")):
            b = action(f"{i + 1}   {caption}", lambda _, idx=i: self.stage(idx), None, "stepButton")
            b.setCheckable(True)
            self.step_group.addButton(b)
            self.step_buttons.append(b)
            stages.addWidget(b, 1)
        self.step_buttons[0].setChecked(True)
        content.addWidget(self.stepper)
        guide = QFrame()
        guide.setObjectName("guideBand")
        guidance = QHBoxLayout(guide)
        guidance.setContentsMargins(16, 11, 16, 11)
        explanation = QVBoxLayout()
        explanation.setSpacing(3)
        owner.guide_title = text("Ouvrez votre première vidéo", "guideTitle")
        owner.guide_copy = text(
            "Choisissez un fichier sur votre ordinateur, ou déposez-le dans l’aperçu.",
            "subtitle",
            True,
        )
        explanation.addWidget(owner.guide_title)
        explanation.addWidget(owner.guide_copy)
        guidance.addLayout(explanation, 1)
        owner.global_badge = text("Analyse en cours", "statusBadge")
        guidance.addWidget(owner.global_badge)
        owner.guide_action = action("Guide rapide", self.next_action)
        guidance.addWidget(owner.guide_action)
        content.addWidget(guide)
        self.stack = QStackedWidget()
        atelier = QWidget()
        atelier_layout = QVBoxLayout(atelier)
        atelier_layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(workspace)
        inspector = panel(QFrame(), "inspectorPanel")
        inspector.setMinimumWidth(285)
        inspector.setMaximumWidth(380)
        inspector_layout = QVBoxLayout(inspector)
        inspector_layout.setContentsMargins(16, 14, 16, 12)
        inspector_layout.addWidget(text("Préparer l’analyse", "section"))
        self.inspector_tabs = QTabWidget()
        self.inspector_tabs.setDocumentMode(True)
        self.inspector_tabs.addTab(source_page(owner), "Source")
        self.inspector_tabs.addTab(rules, "Règles")
        self.inspector_tabs.addTab(settings_page(owner), "Réglages")
        inspector_layout.addWidget(self.inspector_tabs, 1)
        splitter.addWidget(inspector)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([850, 315])
        self.inspector_tabs.currentChanged.connect(self.inspector_changed)
        atelier_layout.addWidget(splitter, 1)
        self.stack.addWidget(atelier)
        panel(results, "resultsPanel")
        results.setMinimumWidth(0)
        results.setMaximumWidth(16777215)
        results.layout().itemAt(0).widget().setText("Événements et comptages")
        owner.event_table.setColumnCount(5)
        owner.event_table.setHorizontalHeaderLabels(
            ["Instant", "Événement", "Règle", "Classe", "Piste"]
        )
        owner.event_table.verticalHeader().setDefaultSectionSize(38)
        owner.results_empty = text(
            "Les événements apparaîtront après une analyse avec des règles.", "subtitle", True
        )
        results.layout().insertWidget(2, owner.results_empty)
        owner.review_video = action("Revoir la vidéo", lambda: self.navigate("atelier"), "film")
        results.layout().insertWidget(3, owner.review_video, alignment=Qt.AlignmentFlag.AlignRight)
        owner.review_video.hide()
        self.stack.addWidget(results)
        session_page = panel(QFrame())
        session_layout = QVBoxLayout(session_page)
        session_layout.setContentsMargins(20, 18, 20, 16)
        session_layout.addWidget(text("Vos analyses enregistrées", "section"))
        owner.sessions_empty = text(
            "Aucune session pour le moment. Lancez une analyse depuis l’atelier vidéo.", wrap=True
        )
        session_layout.addWidget(owner.sessions_empty)
        session_layout.addWidget(history, 1)
        history.show()
        self.stack.addWidget(session_page)
        content.addWidget(self.stack, 1)
        metrics = QFrame()
        metrics.setObjectName("metricsPanel")
        row = QHBoxLayout(metrics)
        row.setContentsMargins(18, 10, 18, 10)
        row.setSpacing(15)
        owner.metric_values = {}
        for i, (key, caption) in enumerate(
            [
                ("tracks", "Trajectoires"),
                ("active", "Objets visibles"),
                ("crossing", "Passages"),
                ("zone_dwell", "Séjours détectés"),
                ("fps", "FPS moteur"),
            ]
        ):
            if i:
                row.addWidget(divider())
            cell = QVBoxLayout()
            cell.setSpacing(3)
            value = text("—" if key == "fps" else "0", "metricValue")
            owner.metric_values[key] = value
            cell.addWidget(value)
            cell.addWidget(text(caption, "metricLabel"))
            row.addLayout(cell, 1)
        self.metrics = metrics
        content.addWidget(metrics)
        root_layout.addLayout(content, 1)
        owner.setCentralWidget(root)
        owner.history_list.currentRowChanged.connect(lambda _: self.refresh())
        legacy.setParent(None)
        legacy.deleteLater()
        self.refresh()

    def navigate(self, page):
        owner = self.owner
        self.current_page = page
        self.stack.setCurrentIndex({"atelier": 0, "results": 1, "sessions": 2}[page])
        self.nav_buttons[page].setChecked(True)
        if page == "results":
            self.current_stage = 3
        elif page == "atelier" and self.current_stage == 3:
            self.current_stage = (
                2 if self.busy_analysis else (1 if owner.rules else (2 if owner.source else 0))
            )
        if page == "atelier":
            self.inspector_tabs.blockSignals(True)
            self.inspector_tabs.setCurrentIndex(min(self.current_stage, 2))
            self.inspector_tabs.blockSignals(False)
        self.refresh()

    def stage(self, index):
        if index in (0, 1) and self.busy_analysis:
            return
        self.current_stage = index
        if index == 3:
            self.navigate("results")
        else:
            self.navigate("atelier")
            self.inspector_tabs.blockSignals(True)
            self.inspector_tabs.setCurrentIndex(index)
            self.inspector_tabs.blockSignals(False)
            self.refresh()

    def inspector_changed(self, index):
        if not self.busy_analysis:
            self.current_stage = index
            self.refresh()

    def draw(self, kind):
        self.stage(1)
        self.owner.draw_rule(kind)

    def finish_zone(self):
        self.owner.canvas.finish_polygon()
        self.refresh()

    def cancel_shape(self):
        self.owner.canvas.cancel_drawing()
        self.refresh()

    def fit_view(self):
        from PySide6.QtCore import QPointF

        self.owner.canvas.zoom = 1.0
        self.owner.canvas.pan = QPointF(0, 0)
        self.owner.canvas.update()

    def next_action(self):
        if self.current_page == "sessions":
            self.navigate("atelier")
        elif self.busy_analysis:
            self.navigate("results" if self.current_page == "atelier" else "atelier")
        elif self.current_stage == 0:
            self.stage(1) if self.owner.canvas.image is not None else self.help()
        elif self.current_stage == 1:
            self.stage(2)
        elif self.current_stage == 2:
            if not Path(self.owner.model.text()).is_file():
                self.owner.select_model()
            else:
                self.stage(3) if self.owner.session_id else self.stage(1)
        else:
            self.navigate("atelier")

    def help(self):
        from PySide6.QtWidgets import QMessageBox

        QMessageBox.information(
            self.owner,
            "Se repérer dans Vision",
            "1. Source : ouvrez une vidéo et vérifiez sa lecture.\n\n"
            "2. Préparation : dessinez des lignes ou des zones. Les règles sont facultatives.\n\n"
            "3. Analyse : choisissez un profil puis cliquez sur « Analyser la vidéo ».\n\n"
            "4. Résultats : filtrez les événements, double-cliquez pour revoir un instant et exportez.\n\n"
            "Sessions retrouve les analyses précédentes. Laboratoire compare deux configurations.\n\n"
            "Raccourcis : Ctrl+O ouvrir, Ctrl+S enregistrer, Espace lecture/pause, F11 plein écran.",
        )

    def refresh(self):
        owner = self.owner
        ready = owner.canvas.image is not None
        has_results = bool(owner.session_id)
        model_ready = Path(owner.model.text()).is_file()
        owner.analyze.setEnabled(ready and model_ready and not self.busy_analysis)
        self.stepper.setVisible(self.current_page != "sessions")
        self.step_buttons[self.current_stage].setChecked(True)
        for i, b in enumerate(self.step_buttons):
            b.setEnabled(
                (i == 0 or ready or (i == 2 and self.busy_analysis) or (i == 3 and has_results))
                and not (self.busy_analysis and i in (0, 1))
            )
            property_value(
                b,
                "complete",
                str(
                    (i == 0 and ready)
                    or (i == 1 and bool(owner.rules))
                    or (i == 2 and has_results and not self.busy_analysis)
                ).lower(),
            )
        captions = {
            "atelier": "Atelier vidéo",
            "results": "Résultats de l’analyse",
            "sessions": "Sessions",
        }
        text_value(owner.page_title, captions[self.current_page])
        section = ("Source", "Préparation", "Analyse", "Résultats")[self.current_stage]
        text_value(
            owner.breadcrumb,
            "Projet / " + ("Sessions" if self.current_page == "sessions" else section),
        )
        self.metrics.setVisible(
            bool(owner.source or has_results) and self.current_page != "sessions"
        )
        owner.results_empty.setVisible(not owner.event_table.rowCount())
        owner.sessions_empty.setVisible(not owner.history_list.count())
        selected_session = owner.history_list.currentItem() is not None
        owner.reopen_button.setEnabled(selected_session and not self.busy_analysis)
        owner.reproduce_button.setEnabled(selected_session and not self.busy_analysis)
        for b in (owner.viewer_line, owner.viewer_zone, owner.source_next):
            b.setEnabled(ready and not self.busy_analysis)
        owner.finish_zone.setVisible(owner.canvas.mode == "zone")
        owner.finish_zone.setEnabled(len(owner.canvas.pending) >= 3)
        owner.cancel_shape.setVisible(bool(owner.canvas.mode))
        owner.fit_view.setVisible(not bool(owner.canvas.mode))
        owner.progress.setVisible(self.busy_analysis)
        owner.fit_view.setEnabled(ready)
        owner.review_video.setEnabled(bool(owner.source))
        self.inspector_tabs.setTabEnabled(0, not self.busy_analysis)
        self.inspector_tabs.setTabEnabled(1, not self.busy_analysis)
        owner.open_button.setText("Changer de vidéo" if ready else "Parcourir les fichiers")
        state = getattr(owner, "_session_status", None)
        if self.busy_analysis:
            badge, badge_state = "Analyse en cours", "busy"
        elif getattr(owner, "_last_error", None):
            badge, badge_state = "À vérifier", "error"
        elif state == "completed":
            badge, badge_state = "Analyse terminée", "ready"
        elif state in ("cancelled", "failed"):
            badge, badge_state = "Résultats partiels", "error"
        else:
            badge, badge_state = ("Vidéo prête" if ready else "Aucune vidéo"), "ready"
        text_value(owner.viewer_badge, badge)
        property_value(owner.viewer_badge, "state", badge_state)
        text_value(owner.global_badge, badge)
        property_value(owner.global_badge, "state", badge_state)
        owner.global_badge.setVisible(
            self.busy_analysis or (self.current_page == "results" and has_results)
        )
        title, copy, cta = (
            "Ouvrez votre première vidéo",
            "Choisissez un fichier, ou déposez-le dans l’aperçu.",
            "Guide rapide",
        )
        if self.current_page == "sessions":
            title, copy, cta = (
                "Retrouvez vos analyses",
                "Sélectionnez une session pour revoir ses événements ou reprendre ses paramètres.",
                "Retour à l’atelier",
            )
        elif owner.canvas.mode:
            title = (
                "Dessinez votre ligne" if owner.canvas.mode == "line" else "Délimitez votre zone"
            )
            copy = (
                "Cliquez deux points dans la vidéo."
                if owner.canvas.mode == "line"
                else f"{len(owner.canvas.pending)} sommet(s). Cliquez « Terminer la zone » après au moins trois points."
            )
            cta = "Passer à l’analyse"
        elif self.busy_analysis:
            title, copy, cta = (
                "Analyse en cours",
                "Les observations sont enregistrées au fil de la vidéo. Pause et arrêt restent disponibles.",
                ("Voir les événements" if self.current_page == "atelier" else "Revoir la vidéo"),
            )
        elif self.current_stage == 0 and ready:
            title, copy, cta = (
                "Votre source est prête",
                "Vérifiez la lecture, puis définissez les passages ou les zones qui vous intéressent.",
                "Préparer les règles",
            )
        elif self.current_stage == 1:
            title, copy, cta = (
                "Définissez ce que vous souhaitez compter",
                f"{len(owner.rules)} règle(s) configurée(s). Dessinez une ligne ou une zone dans l’aperçu.",
                "Passer à l’analyse",
            )
        elif self.current_stage == 2 and not model_ready:
            title, copy, cta = (
                "Choisissez le fichier de détection",
                "Le fichier configuré est introuvable. Sélectionnez un fichier local compatible pour lancer l’analyse.",
                "Choisir un fichier",
            )
        elif self.current_stage == 2:
            title, copy, cta = (
                "Vérifiez les réglages puis analysez",
                "Choisissez un profil à droite, puis utilisez le bouton « Analyser la vidéo ».",
                ("Voir les résultats" if has_results else "Revoir les règles"),
            )
        elif self.current_stage == 3:
            title, copy, cta = (
                "Inspectez et partagez vos observations",
                "Double-cliquez sur un événement pour retrouver son instant. Les exports sont disponibles après analyse.",
                "Revoir la vidéo",
            )
        text_value(owner.guide_title, title)
        text_value(owner.guide_copy, copy)
        text_value(owner.guide_action, cta)
        owner.guide_action.setEnabled(not owner.canvas.mode)
