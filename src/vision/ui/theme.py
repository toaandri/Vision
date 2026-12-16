from pathlib import Path

from PySide6.QtGui import QColor, QFont, QPalette

STYLE = """
QWidget { font-family:'Segoe UI'; font-size:13px; color:#20313a; }
QMainWindow { background:#eef1f3; }
QDialog, QMessageBox { background:#f4f6f7; }
QMenu { background:#ffffff; border:1px solid #cbd4d8; border-radius:6px; padding:6px; }
QLabel { background:transparent; }
QLabel#pageTitle { font-family:'Bahnschrift'; font-size:27px; font-weight:600; color:#20313a; }
QLabel#subtitle, QLabel#breadcrumb { font-size:12px; color:#58666d; }
QLabel#section { font-size:15px; font-weight:700; padding:5px 0; color:#243b45; }
QLabel#guideTitle { font-size:15px; font-weight:700; color:#243b45; }
QLabel#metricValue { font-family:'Bahnschrift'; font-size:24px; font-weight:600; color:#243b45; }
QLabel#metricLabel { font-size:12px; color:#58666d; }
QLabel#statusBadge { background:#e8f1ee; color:#315d50; border:1px solid #ccdcd5; border-radius:6px; padding:5px 10px; font-size:12px; font-weight:600; }
QLabel#statusBadge[state="busy"] { background:#e4eff0; color:#17666d; border-color:#c5d9dc; }
QLabel#statusBadge[state="error"] { background:#f7ece4; color:#80502d; border-color:#e7d2c2; }
QFrame#panel, QFrame#card, QFrame#sidebar, QFrame#viewerPanel, QFrame#inspectorPanel, QFrame#resultsPanel {
    background:#ffffff; border:1px solid #cbd4d8; border-radius:8px;
}
QFrame#guideBand { background:#e7ecee; border:1px solid #d3dade; border-radius:6px; }
QFrame#metricsPanel { background:#ffffff; border:1px solid #cbd4d8; border-radius:6px; }
QFrame#sourceCard { background:#f4f6f7; border:1px solid #d7dfe2; border-radius:6px; }
QFrame#divider { color:#d5dcdf; background:#d5dcdf; border:0; max-width:1px; }
QFrame#nav { background:#18333d; border:0; border-radius:8px; }
QFrame#nav QLabel { color:#bdcbd0; }
QFrame#nav QLabel#navBrand { color:white; font-family:'Bahnschrift'; font-size:28px; font-weight:600; }
QFrame#nav QLabel#navCaption { color:#bdcbd0; font-size:12px; }
QFrame#nav QLabel#localBadge { color:#c5ddd2; font-size:12px; padding:8px; background:#23434a; border-radius:5px; }
QFrame#nav QLabel#navHelp { color:#aabdc4; font-size:12px; }
QPushButton { background:#ffffff; color:#263b44; border:1px solid #c7d1d5; border-radius:5px; padding:8px 13px; min-height:19px; font-weight:600; }
QPushButton:hover { background:#f0f4f5; border-color:#718d96; }
QPushButton:pressed { background:#e4ebed; }
QPushButton:focus { border:2px solid #08747a; padding:7px 12px; }
QPushButton:disabled { color:#7f8e94; background:#edf0f1; border-color:#d8dfe2; }
QPushButton#primary { background:#08747a; color:white; border:1px solid #08747a; }
QPushButton#primary:hover { background:#09666b; }
QPushButton#primary:disabled { background:#b8c5c8; border-color:#b8c5c8; color:#f2f5f5; }
QPushButton#navButton { text-align:left; background:transparent; border:1px solid transparent; color:#c2d0d5; padding:11px 12px; border-radius:5px; }
QPushButton#navButton:hover { background:#23434a; color:white; }
QPushButton#navButton:checked { background:#294b54; border:1px solid #52717a; color:white; }
QPushButton#navButton[keyboardFocus="true"] { border:2px solid #8fc2c4; }
QPushButton#navFooter { text-align:left; background:transparent; color:#bdcbd0; border:0; padding:10px 12px; }
QPushButton#navFooter:hover { background:#23434a; }
QPushButton#stepButton { text-align:left; color:#58666d; background:transparent; border:1px solid transparent; border-radius:5px; padding:10px 12px; }
QPushButton#stepButton:checked { color:#075d63; background:#ffffff; border:1px solid #b8c8cd; }
QPushButton#stepButton[complete="true"] { color:#315d50; }
QPushButton#stepButton:disabled { color:#87949a; }
QPushButton#compact { padding:5px 10px; min-height:17px; font-size:12px; }
QPushButton#disclosure { text-align:left; background:#eef1f3; border:1px solid #d1d9dc; }
QPushButton#danger { color:#a3372f; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background:#ffffff; color:#20313a; border:1px solid #c7d1d5; border-radius:4px; padding:7px; min-height:20px; selection-background-color:#08747a; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border:2px solid #08747a; padding:6px; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled { background:#edf0f1; color:#7f8e94; }
QComboBox::drop-down { width:23px; border:0; }
QComboBox QAbstractItemView { background:white; color:#20313a; selection-background-color:#e4ebed; selection-color:#20313a; }
QCheckBox { spacing:8px; padding:4px 0; background:transparent; }
QCheckBox::indicator { width:17px; height:17px; border:1px solid #879ba2; border-radius:3px; background:white; }
QCheckBox::indicator:checked { background:#08747a; border-color:#08747a; }
QCheckBox::indicator:disabled { background:#dce2e4; border-color:#bac5c9; }
QTableWidget, QListWidget { background:#ffffff; border:1px solid #cbd4d8; border-radius:6px; gridline-color:#e1e6e8; alternate-background-color:#f4f6f7; selection-background-color:#e3edef; selection-color:#20313a; }
QListWidget::item { padding:11px 8px; border-bottom:1px solid #e1e6e8; }
QListWidget::item:selected { background:#e3edef; border-left:3px solid #08747a; }
QHeaderView::section { background:#edf1f2; color:#465961; border:0; border-bottom:1px solid #cbd4d8; padding:10px 8px; font-weight:600; }
QTabWidget::pane { border:0; background:transparent; }
QTabBar::tab { background:transparent; color:#58666d; padding:10px 13px; font-weight:600; border-bottom:2px solid transparent; }
QTabBar::tab:selected { color:#075d63; border-bottom:2px solid #08747a; }
QTabBar::tab:hover { background:#edf1f2; }
QScrollArea { border:0; background:transparent; }
QScrollArea QWidget { background:transparent; }
QScrollBar:vertical { background:transparent; width:8px; margin:0; }
QScrollBar::handle:vertical { background:#bac6ca; border-radius:4px; min-height:28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QSplitter::handle { background:transparent; width:12px; }
QSlider::groove:horizontal { height:5px; background:#d4dde0; border-radius:2px; }
QSlider::sub-page:horizontal { background:#08747a; border-radius:2px; }
QSlider::handle:horizontal { background:#08747a; border:2px solid #ffffff; width:13px; height:13px; margin:-5px 0; border-radius:7px; }
QProgressBar { border:0; background:#dce3e5; border-radius:2px; height:6px; text-align:center; color:#465961; }
QProgressBar::chunk { background:#08747a; border-radius:2px; }
QStatusBar { background:#e7ecee; color:#465961; padding:4px 10px; font-size:12px; }
QToolTip { color:white; background:#203943; border:0; border-radius:4px; padding:7px; }
QLabel#emptyTitle { color:#f1f7fa; font-size:24px; font-weight:600; }
QLabel#emptyCopy { color:#aec6d0; font-size:13px; }
QFrame#emptyPanel { background:transparent; border:0; }
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette = QPalette()
    for role, value in [
        (QPalette.ColorRole.Window, "#eef1f3"),
        (QPalette.ColorRole.WindowText, "#20313a"),
        (QPalette.ColorRole.Base, "#ffffff"),
        (QPalette.ColorRole.AlternateBase, "#f4f6f7"),
        (QPalette.ColorRole.Text, "#20313a"),
        (QPalette.ColorRole.Button, "#ffffff"),
        (QPalette.ColorRole.ButtonText, "#263b44"),
        (QPalette.ColorRole.Highlight, "#08747a"),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
    ]:
        palette.setColor(role, QColor(value))
    app.setPalette(palette)
    app.setFont(QFont("Segoe UI", 10))
    assets = Path(__file__).parent / "assets"
    tick, up, down = [
        (assets / f"{name}.svg").as_posix() for name in ("check", "chevron-up", "chevron-down")
    ]
    app.setStyleSheet(
        STYLE
        + f'''
    QCheckBox::indicator:checked {{ image:url("{tick}"); }}
    QSpinBox, QDoubleSpinBox {{ padding-right:24px; }}
    QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin:border;
        subcontrol-position:top right; width:21px; border:0; background:#eef1f3; }}
    QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin:border;
        subcontrol-position:bottom right; width:21px; border:0; background:#eef1f3; }}
    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image:url("{up}"); width:10px; height:7px; }}
    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image:url("{down}"); width:10px; height:7px; }}
    QComboBox::down-arrow {{ image:url("{down}"); width:10px; height:7px; }}
    '''
    )
