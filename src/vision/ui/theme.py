from pathlib import Path

from PySide6.QtGui import QColor, QFont, QPalette

STYLE = """
QWidget { font-family:'Segoe UI'; font-size:13px; color:#142d38; }
QMainWindow { background:#edf5f6; }
QDialog, QMessageBox { background:#f4f9fa; }
QMenu { background:#f7fbfc; border:1px solid #bfd7de; border-radius:9px; padding:8px; }
QLabel { background:transparent; }
QLabel#pageTitle { font-family:'Bahnschrift'; font-size:27px; font-weight:600; color:#142d38; }
QLabel#subtitle, QLabel#breadcrumb { font-size:12px; color:#526b78; }
QLabel#section { font-size:15px; font-weight:700; padding:5px 0; color:#173743; }
QLabel#guideTitle { font-size:15px; font-weight:700; color:#16414d; }
QLabel#metricValue { font-family:'Bahnschrift'; font-size:24px; font-weight:600; color:#16414d; }
QLabel#metricLabel { font-size:12px; color:#526b78; }
QLabel#statusBadge { background:#e4f1ef; color:#256357; border:1px solid #d0e5df; border-radius:11px; padding:5px 11px; font-size:12px; font-weight:600; }
QLabel#statusBadge[state="busy"] { background:#def1f3; color:#086c7b; border-color:#b7dde2; }
QLabel#statusBadge[state="error"] { background:#fff0e1; color:#915016; border-color:#f0d9bd; }
QFrame#glass, QFrame#card, QFrame#sidebar, QFrame#viewerGlass, QFrame#inspectorGlass {
    background:rgba(255,255,255,205); border:1px solid rgba(255,255,255,245); border-radius:18px;
}
QFrame#guideBand { background:rgba(255,255,255,135); border:1px solid rgba(255,255,255,215); border-radius:13px; }
QFrame#metricsGlass { background:rgba(255,255,255,170); border:1px solid rgba(255,255,255,225); border-radius:12px; }
QFrame#sourceCard { background:#edf5f6; border:1px solid #dce9ec; border-radius:10px; }
QFrame#divider { color:#c5d8dc; background:#c5d8dc; border:0; max-width:1px; }
QFrame#nav { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #142f39,stop:1 #102a32); border:0; border-radius:18px; }
QFrame#nav QLabel { color:#afc7d0; }
QFrame#nav QLabel#navBrand { color:white; font-family:'Bahnschrift'; font-size:28px; font-weight:600; }
QFrame#nav QLabel#navCaption { color:#a9c4ce; font-size:12px; }
QFrame#nav QLabel#localBadge { color:#bdded4; font-size:12px; padding:8px; background:rgba(175,222,218,15); border-radius:8px; }
QFrame#nav QLabel#navHelp { color:#9bb8c3; font-size:12px; }
QPushButton { background:#f8fcfc; color:#224550; border:1px solid #cadce0; border-radius:8px; padding:8px 13px; min-height:19px; font-weight:600; }
QPushButton:hover { background:#e9f6f6; border-color:#75afb8; }
QPushButton:pressed { background:#daeeee; }
QPushButton:focus { border:2px solid #087f8c; padding:7px 12px; }
QPushButton:disabled { color:#879ba5; background:#edf3f5; border-color:#dce7eb; }
QPushButton#primary { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #087f8c,stop:1 #076877); color:white; border:1px solid #0a7380; }
QPushButton#primary:hover { background:#098d9b; }
QPushButton#primary:disabled { background:#b5cbd0; border-color:#b5cbd0; color:#eff6f7; }
QPushButton#navButton { text-align:left; background:transparent; border:1px solid transparent; color:#bed1d8; padding:12px 13px; border-radius:10px; }
QPushButton#navButton:hover { background:rgba(195,229,232,10); color:white; }
QPushButton#navButton:checked { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #275463,stop:1 #244b57); border:1px solid #3b616b; color:white; }
QPushButton#navButton[keyboardFocus="true"] { border:2px solid #7abec5; }
QPushButton#navFooter { text-align:left; background:transparent; color:#b3cdd4; border:0; padding:10px 12px; }
QPushButton#navFooter:hover { background:rgba(190,225,230,10); }
QPushButton#stepButton { text-align:left; color:#627985; background:transparent; border:1px solid transparent; border-radius:10px; padding:11px 12px; }
QPushButton#stepButton:checked { color:#086978; background:rgba(255,255,255,220); border:1px solid #bbd8de; }
QPushButton#stepButton[complete="true"] { color:#256b62; }
QPushButton#stepButton:disabled { color:#92a5ad; }
QPushButton#compact { padding:5px 10px; min-height:17px; font-size:12px; }
QPushButton#disclosure { text-align:left; background:#edf5f6; border:1px solid #d7e5e8; }
QPushButton#danger { color:#a3372f; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background:#fcfefe; color:#183943; border:1px solid #c8dce1; border-radius:7px; padding:7px; min-height:20px; selection-background-color:#087f8c; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border:2px solid #087f8c; padding:6px; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled { background:#eff4f5; color:#859da6; }
QComboBox::drop-down { width:23px; border:0; }
QComboBox QAbstractItemView { background:white; color:#142d38; selection-background-color:#dbefef; selection-color:#16414d; }
QCheckBox { spacing:8px; padding:4px 0; background:transparent; }
QCheckBox::indicator { width:17px; height:17px; border:1px solid #94b4be; border-radius:4px; background:white; }
QCheckBox::indicator:checked { background:#087f8c; border-color:#087f8c; }
QCheckBox::indicator:disabled { background:#d7e4e7; border-color:#bacdd3; }
QTableWidget, QListWidget { background:rgba(255,255,255,160); border:1px solid #d7e5e9; border-radius:9px; gridline-color:#e1ecef; alternate-background-color:#f3f8f9; selection-background-color:#d8efef; selection-color:#163c48; }
QListWidget::item { padding:11px 8px; border-bottom:1px solid #e1ecef; }
QListWidget::item:selected { background:#ddf0f1; border-left:3px solid #087f8c; }
QHeaderView::section { background:#ecf4f6; color:#436371; border:0; border-bottom:1px solid #cbdfe5; padding:10px 8px; font-weight:600; }
QTabWidget::pane { border:0; background:transparent; }
QTabBar::tab { background:transparent; color:#5d7885; padding:11px 13px; font-weight:600; border-bottom:2px solid transparent; }
QTabBar::tab:selected { color:#087380; border-bottom:2px solid #087f8c; }
QTabBar::tab:hover { background:#edf6f7; }
QScrollArea { border:0; background:transparent; }
QScrollArea QWidget { background:transparent; }
QScrollBar:vertical { background:transparent; width:8px; margin:0; }
QScrollBar::handle:vertical { background:#b4cbd3; border-radius:4px; min-height:28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QSplitter::handle { background:transparent; width:12px; }
QSlider::groove:horizontal { height:5px; background:#ccdee4; border-radius:2px; }
QSlider::sub-page:horizontal { background:#168999; border-radius:2px; }
QSlider::handle:horizontal { background:#087380; border:2px solid #ffffff; width:13px; height:13px; margin:-5px 0; border-radius:8px; }
QProgressBar { border:0; background:#dfebee; border-radius:3px; height:6px; text-align:center; color:#446775; }
QProgressBar::chunk { background:#168999; border-radius:3px; }
QStatusBar { background:#e4eff2; color:#446471; padding:4px 10px; font-size:12px; }
QToolTip { color:white; background:#193a45; border:0; border-radius:5px; padding:7px; }
QLabel#emptyTitle { color:#f1f7fa; font-size:24px; font-weight:600; }
QLabel#emptyCopy { color:#aec6d0; font-size:13px; }
QFrame#emptyPanel { background:transparent; border:0; }
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette = QPalette()
    for role, value in [
        (QPalette.ColorRole.Window, "#edf5f6"),
        (QPalette.ColorRole.WindowText, "#142d38"),
        (QPalette.ColorRole.Base, "#ffffff"),
        (QPalette.ColorRole.AlternateBase, "#f3f8f9"),
        (QPalette.ColorRole.Text, "#142d38"),
        (QPalette.ColorRole.Button, "#f8fcfc"),
        (QPalette.ColorRole.ButtonText, "#224550"),
        (QPalette.ColorRole.Highlight, "#087f8c"),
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
        subcontrol-position:top right; width:21px; border:0; background:#edf5f6; }}
    QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin:border;
        subcontrol-position:bottom right; width:21px; border:0; background:#edf5f6; }}
    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image:url("{up}"); width:10px; height:7px; }}
    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image:url("{down}"); width:10px; height:7px; }}
    QComboBox::down-arrow {{ image:url("{down}"); width:10px; height:7px; }}
    '''
    )
