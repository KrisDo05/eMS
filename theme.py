"""The eMS dark engineering workspace palette, shared by all Qt surfaces."""
from PySide6.QtGui import QColor, QPalette

BG="#0f1724"
SURFACE="#162233"
SURFACE_ALT="#19283b"
BORDER="#2c3b50"
TEXT="#e7eef8"
MUTED="#9aacc2"
ACCENT="#6399ff"
BLUE="#2d67e2"
NAV="#121f32"
SUCCESS="#56d39b"
WARNING="#f5bb65"
DANGER="#f18489"

STYLE = """
QWidget {font-family:'Segoe UI';font-size:14px;color:#e7eef8;background:#0f1724;}
QLabel {background:transparent;}
QLabel#title {font-size:30px;font-weight:700;color:#f2f6fc;}
QLabel#muted {color:#9aacc2;}
QLabel#section {font-size:16px;font-weight:700;color:#e7eef8;}
QLabel#eyebrow {font-size:11px;font-weight:600;color:#8ba0bb;}
QFrame#sidebar {background:#121f32;border-right:1px solid #243349;}
QFrame#sidebar QLabel {background:transparent;}
QFrame#sidebar QPushButton {background:transparent;color:#b5c5da;border:0;text-align:left;padding:11px 12px;font-weight:500;border-radius:7px;}
QFrame#sidebar QPushButton:hover {background:#1d304a;color:#f1f5fb;}
QFrame#sidebar QPushButton:checked {background:#244575;color:#f5f8ff;font-weight:600;border-left:3px solid #6399ff;padding-left:9px;}
QFrame#sidebar QComboBox {background:#17263b;}
QFrame#card {background:#162233;border:1px solid #2c3b50;border-radius:12px;}
QFrame#card QLabel {background:transparent;}
QFrame#card QWidget#cardBody {background:transparent;}
QLabel#metricValue {font-size:32px;font-weight:750;color:#f0f5fe;}
QLabel#metricLabel {font-size:13px;color:#a8bbd1;}
QLabel#metricNote {font-size:11px;color:#93a9c4;}
QLabel#statusPill {background:#1d3151;border:1px solid #344c70;border-radius:8px;color:#a9c6ff;padding:6px 10px;font-size:12px;font-weight:600;}
QPushButton {background:#1a293d;color:#e5edfa;border:1px solid #34455e;border-radius:7px;padding:9px 13px;font-weight:600;}
QPushButton:hover {background:#253953;border-color:#5275a0;}
QPushButton:pressed {background:#14253c;}
QPushButton:disabled {background:#162131;color:#60738d;border-color:#27364b;}
QPushButton#primary {background:#2d67e2;color:white;border:1px solid #3e7bf5;}
QPushButton#primary:hover {background:#3979ee;}
QPushButton#primary:disabled {background:#213653;color:#8197b5;border-color:#2a405f;}
QPushButton#quiet {background:transparent;color:#9abfff;border:0;text-align:left;padding:6px 2px;}
QPushButton#quiet:hover {color:white;}
QLineEdit,QComboBox,QDateEdit,QSpinBox,QDoubleSpinBox,QTextEdit,QPlainTextEdit {
    background:#172437;color:#e7eef8;border:1px solid #34455e;border-radius:7px;padding:9px;
    selection-background-color:#2d67e2;selection-color:#ffffff;
}
QLineEdit:focus,QComboBox:focus,QDateEdit:focus,QTextEdit:focus,QPlainTextEdit:focus {border:1px solid #6399ff;}
QLineEdit:disabled,QComboBox:disabled,QDateEdit:disabled {color:#7a8fa8;background:#182332;}
QPlainTextEdit {font-family:Consolas;}

QComboBox QAbstractItemView {background:#19283b;border:1px solid #34455e;selection-background-color:#294c7b;selection-color:#ffffff;padding:4px;}
QTableWidget,QTreeWidget,QListWidget {background:#162233;color:#e7eef8;border:1px solid #2c3b50;border-radius:9px;gridline-color:#2b3a50;alternate-background-color:#19283b;outline:0;selection-background-color:#254675;selection-color:#ffffff;}
QTableWidget::item:selected,QTreeWidget::item:selected,QListWidget::item:selected {background:#254675;color:#ffffff;}
QHeaderView {background:#1a293d;}
QHeaderView::section {background:#1c2c42;color:#b3c6de;border:0;border-bottom:1px solid #32435b;padding:10px;font-weight:600;}
QTableCornerButton::section {background:#1c2c42;border:0;}
QMenu {background:#19283b;color:#e7eef8;border:1px solid #34455e;padding:5px;}
QMenu::item {padding:8px 22px;}
QMenu::item:selected {background:#294c7b;}
QMenu::item:disabled {color:#71849b;}
QToolTip {background:#25364d;color:#f0f5ff;border:1px solid #455b78;padding:6px;}
QTabWidget::pane {background:#162233;border:1px solid #2c3b50;border-radius:7px;}
QTabBar::tab {background:#1a293d;color:#a9bed6;border:1px solid #34455e;border-radius:6px;padding:8px 13px;margin-right:4px;}
QTabBar::tab:selected {background:#244575;color:#f2f7ff;border-color:#5275a0;}
QTabBar::tab:hover {background:#263951;}
QGroupBox {border:1px solid #34455e;border-radius:8px;margin-top:12px;padding-top:10px;}
QGroupBox::title {subcontrol-origin:margin;left:10px;padding:0 4px;color:#a9bed6;}
QProgressBar {border:0;background:#24354b;border-radius:5px;text-align:center;min-height:10px;max-height:10px;}
QProgressBar::chunk {background:#467bea;border-radius:5px;}
QScrollArea {border:0;background:transparent;}
QScrollBar:vertical {background:transparent;width:10px;margin:0;}
QScrollBar:horizontal {background:transparent;height:10px;margin:0;}
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {background:#425875;border-radius:5px;min-width:20px;min-height:20px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QSplitter::handle {background:transparent;}
QCalendarWidget QWidget {alternate-background-color:#1c2d43;}
QCalendarWidget QToolButton {color:#e7eef8;background:#1a293d;}
QCalendarWidget QAbstractItemView {selection-background-color:#2d67e2;selection-color:white;}
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette=QPalette()
    roles={
        QPalette.ColorRole.Window:BG,QPalette.ColorRole.WindowText:TEXT,
        QPalette.ColorRole.Base:SURFACE,QPalette.ColorRole.AlternateBase:SURFACE_ALT,
        QPalette.ColorRole.Text:TEXT,QPalette.ColorRole.Button:SURFACE_ALT,
        QPalette.ColorRole.ButtonText:TEXT,QPalette.ColorRole.Highlight:"#254675",
        QPalette.ColorRole.HighlightedText:"#ffffff",QPalette.ColorRole.ToolTipBase:SURFACE_ALT,
        QPalette.ColorRole.ToolTipText:TEXT,QPalette.ColorRole.PlaceholderText:MUTED,
        QPalette.ColorRole.Link:ACCENT,QPalette.ColorRole.Dark:"#283b53",
        QPalette.ColorRole.Light:"#415976",QPalette.ColorRole.Mid:"#30435c",
    }
    for role,color in roles.items():palette.setColor(role,QColor(color))
    for role in (QPalette.ColorRole.Text,QPalette.ColorRole.WindowText,QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled,role,QColor("#71849b"))
    app.setPalette(palette);app.setStyleSheet(STYLE)


def nav_icon(key):
    """Small consistent monochrome navigation glyphs, drawn at display DPI."""
    from PySide6.QtCore import Qt, QRectF, QPointF
    from PySide6.QtGui import QPixmap, QPainter, QPen, QIcon
    pm=QPixmap(40,40);pm.fill(Qt.GlobalColor.transparent)
    p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(2,2)
    pen=QPen(QColor("#b9cce5"),1.45);pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen);p.setBrush(Qt.BrushStyle.NoBrush)
    def line(x1,y1,x2,y2):p.drawLine(QPointF(x1,y1),QPointF(x2,y2))
    def rect(x,y,w,h,r=1.5):p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    if key=="overview":
        for x in (2.5,11):
            for y in (2.5,11):rect(x,y,6.5,6.5,1)
    elif key=="projects":
        rect(2,5,16,12,1.7);line(3,5,3,3);line(3,3,8,3);line(8,3,10,5)
    elif key=="customers":
        p.drawEllipse(QRectF(7,2,6,6));p.drawArc(QRectF(3.5,10,13,11),0,180*16)
    elif key=="standards":
        rect(2.5,2.5,15,15)
        for y in (6,10,14):line(6,y,14,y)
    elif key=="library":
        rect(2.5,3,15,14);line(2.5,7,17.5,7);line(10,7,10,17)
    elif key=="settings":
        rect(2.5,3,15,14);line(2.5,12,17.5,12);line(12,14.5,15,14.5)
    else:
        p.drawEllipse(QRectF(2.5,2.5,15,15));p.drawArc(QRectF(7,5,6,6),-25*16,220*16);line(10,11,10,12);line(10,14.5,10,15)
    p.end();pm.setDevicePixelRatio(2)
    return QIcon(pm)
