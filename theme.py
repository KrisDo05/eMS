"""eMS graphite and teal engineering workspace, shared by every Qt surface."""
from PySide6.QtGui import QColor, QPalette

BG="#10191d"
SURFACE="#19272c"
SURFACE_ALT="#202f35"
BORDER="#31444a"
TEXT="#eaf3f2"
MUTED="#a0b4b9"
ACCENT="#65d9cb"
BLUE="#08786e"
NAV="#111e22"
SUCCESS="#67dba5"
WARNING="#f5bd70"
DANGER="#f3979b"

STYLE = """
QWidget {font-family:'Segoe UI';font-size:14px;color:#eaf3f2;background:#10191d;}
QLabel {background:transparent;}
QLabel#title {font-size:26px;font-weight:700;color:#f2faf9;}
QLabel#muted {color:#a0b4b9;}
QLabel#section {font-size:16px;font-weight:700;color:#eaf3f2;}
QLabel#eyebrow {font-size:12px;font-weight:600;color:#91a8ad;}
QFrame#sidebar {background:#111e22;border-right:1px solid #293d42;}
QFrame#sidebar QLabel {background:transparent;}
QFrame#sidebar QPushButton {background:transparent;color:#c0d1d3;border:0;text-align:left;padding:11px 12px;font-weight:500;border-radius:7px;}
QFrame#sidebar QPushButton:hover {background:#23393e;color:#f1faf9;}
QFrame#sidebar QPushButton:checked {background:#194b47;color:#f4fffc;font-weight:700;border-left:3px solid #65d9cb;padding-left:9px;}
QFrame#sidebar QComboBox {background:#1a2b30;}
QFrame#card {background:#19272c;border:1px solid #31444a;border-radius:8px;}
QFrame#card QLabel {background:transparent;}
QFrame#card QWidget#cardBody {background:transparent;}
QLabel#metricValue {font-size:32px;font-weight:750;color:#f0faf8;}
QLabel#metricLabel {font-size:13px;color:#aac0c1;}
QLabel#metricNote {font-size:11px;color:#9db1b6;}
QLabel#statusPill {background:#203c3c;border:1px solid #335850;border-radius:8px;color:#adf0e6;padding:6px 10px;font-size:12px;font-weight:600;}
QPushButton {background:#203238;color:#e7f1f0;border:1px solid #3a5056;border-radius:7px;padding:9px 13px;font-weight:600;}
QPushButton:hover {background:#294147;border-color:#518b83;}
QPushButton:pressed {background:#162b30;}
QPushButton:disabled {background:#18262a;color:#6f8589;border-color:#293c41;}
QPushButton#primary {background:#08786e;color:white;border:1px solid #29a497;}
QPushButton#primary:hover {background:#087e71;}
QPushButton#primary:disabled {background:#233e3e;color:#8aa6a7;border-color:#2c4848;}
QPushButton#quiet {background:transparent;color:#9ce9df;border:0;text-align:left;padding:6px 2px;}
QPushButton#quiet:hover {color:white;}
QLineEdit,QComboBox,QDateEdit,QSpinBox,QDoubleSpinBox,QTextEdit,QPlainTextEdit {
    background:#18292e;color:#eaf3f2;border:1px solid #3a5056;border-radius:7px;padding:9px;
    selection-background-color:#08786e;selection-color:#ffffff;
}
QLineEdit:focus,QComboBox:focus,QDateEdit:focus,QTextEdit:focus,QPlainTextEdit:focus {border:1px solid #65d9cb;}
QLineEdit:disabled,QComboBox:disabled,QDateEdit:disabled {color:#859ca1;background:#19272b;}
QPlainTextEdit {font-family:Consolas;}

QComboBox QAbstractItemView {background:#202f35;border:1px solid #3a5056;selection-background-color:#20534e;selection-color:#ffffff;padding:4px;}
QTableWidget,QTreeWidget,QListWidget,QTableView,QTreeView {background:#19272c;color:#eaf3f2;border:1px solid #31444a;border-radius:9px;gridline-color:#2f4248;alternate-background-color:#202f35;outline:0;selection-background-color:#20534e;selection-color:#ffffff;}
QTableWidget::item:selected,QTreeWidget::item:selected,QListWidget::item:selected,QTableView::item:selected,QTreeView::item:selected {background:#20534e;color:#ffffff;}
QHeaderView {background:#203238;}
QHeaderView::section {background:#22363b;color:#b9ced0;border:0;border-bottom:1px solid #344b50;padding:10px;font-weight:600;}
QTableCornerButton::section {background:#22363b;border:0;}
QMenu {background:#202f35;color:#eaf3f2;border:1px solid #3a5056;padding:5px;}
QMenu::item {padding:8px 22px;}
QMenu::item:selected {background:#20534e;}
QMenu::item:disabled {color:#7d969a;}
QToolTip {background:#2b4145;color:#f0faf8;border:1px solid #49646a;padding:6px;}
QTabWidget::pane {background:#19272c;border:1px solid #31444a;border-radius:7px;}
QTabBar::tab {background:#203238;color:#afc6c9;border:1px solid #3a5056;border-radius:6px;padding:8px 13px;margin-right:4px;}
QTabBar::tab:selected {background:#194b47;color:#f2faf9;border-color:#518b83;}
QTabBar::tab:hover {background:#2b4448;}
QGroupBox {border:1px solid #3a5056;border-radius:8px;margin-top:12px;padding-top:10px;}
QGroupBox::title {subcontrol-origin:margin;left:10px;padding:0 4px;color:#afc6c9;}
QProgressBar {border:0;background:#2a4147;border-radius:5px;text-align:center;min-height:10px;max-height:10px;}
QProgressBar::chunk {background:#48baac;border-radius:5px;}
QScrollArea {border:0;background:transparent;}
QScrollBar:vertical {background:transparent;width:10px;margin:0;}
QScrollBar:horizontal {background:transparent;height:10px;margin:0;}
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {background:#415e63;border-radius:5px;min-width:20px;min-height:20px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QSplitter::handle {background:#293d42;}\nQSplitter::handle:hover {background:#65d9cb;}
QFrame#workspaceBar {background:#19272c;border-bottom:1px solid #31444a;}\nQFrame#workspaceBar QLabel {background:transparent;}\nQFrame#projectInspector {background:#19272c;border:1px solid #31444a;border-radius:8px;}\nQFrame#projectInspector QLabel {background:transparent;}\nQLabel#projectName {font-size:21px;font-weight:750;color:#eaf3f2;}\nQLabel#projectCode {font-size:14px;font-weight:700;color:#65d9cb;}\nQLabel#stepCurrent {background:#194b47;color:#d9fff9;border:1px solid #65d9cb;border-radius:6px;padding:10px;font-weight:700;}\nQLabel#stepDone {background:#203c3c;color:#adf0e6;border:1px solid #335850;border-radius:6px;padding:10px;}\nQLabel#stepPending {background:#19272c;color:#a0b4b9;border:1px solid #31444a;border-radius:6px;padding:10px;}\nQLabel#metricValue {font-size:34px;font-weight:750;}\nQCalendarWidget QWidget {alternate-background-color:#233a3f;}
QCalendarWidget QToolButton {color:#eaf3f2;background:#203238;}
QCalendarWidget QAbstractItemView {selection-background-color:#08786e;selection-color:white;}
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette=QPalette()
    roles={
        QPalette.ColorRole.Window:BG,QPalette.ColorRole.WindowText:TEXT,
        QPalette.ColorRole.Base:SURFACE,QPalette.ColorRole.AlternateBase:SURFACE_ALT,
        QPalette.ColorRole.Text:TEXT,QPalette.ColorRole.Button:SURFACE_ALT,
        QPalette.ColorRole.ButtonText:TEXT,QPalette.ColorRole.Highlight:"#20534e",
        QPalette.ColorRole.HighlightedText:"#ffffff",QPalette.ColorRole.ToolTipBase:SURFACE_ALT,
        QPalette.ColorRole.ToolTipText:TEXT,QPalette.ColorRole.PlaceholderText:MUTED,
        QPalette.ColorRole.Link:ACCENT,QPalette.ColorRole.Dark:"#30474c",
        QPalette.ColorRole.Light:"#425f64",QPalette.ColorRole.Mid:"#344b51",
    }
    for role,color in roles.items():palette.setColor(role,QColor(color))
    for role in (QPalette.ColorRole.Text,QPalette.ColorRole.WindowText,QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled,role,QColor("#7d969a"))
    app.setPalette(palette);app.setStyleSheet(STYLE);app.setWindowIcon(brand_icon())


def nav_icon(key):
    """Small consistent monochrome navigation glyphs, drawn at display DPI."""
    from PySide6.QtCore import Qt, QRectF, QPointF
    from PySide6.QtGui import QPixmap, QPainter, QPen, QIcon
    pm=QPixmap(40,40);pm.fill(Qt.GlobalColor.transparent)
    p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(2,2)
    pen=QPen(QColor("#aecbc9"),1.45);pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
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


def brand_icon():
    """Original eMS monogram; no external assets or runtime font package required."""
    from PySide6.QtCore import Qt, QRectF
    from PySide6.QtGui import QPixmap, QPainter, QFont, QIcon
    icon=QIcon()
    for size in (16,24,32,48,64,128):
        pm=QPixmap(size,size);pm.fill(Qt.GlobalColor.transparent)
        p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(ACCENT))
        p.drawRoundedRect(QRectF(0,0,size,size),size*.15,size*.15)
        p.setPen(QColor(BG));font=QFont("Segoe UI");font.setBold(True);font.setPixelSize(max(7,round(size*.38)))
        p.setFont(font);p.drawText(QRectF(0,0,size,size),Qt.AlignmentFlag.AlignCenter,"eMS")
        p.end();icon.addPixmap(pm)
    return icon
