"""eMS Original industrial orange / graphite design system (KUKA-inspired palette)."""
from PySide6.QtGui import QColor, QPalette

BG="#F1F3F5"
SURFACE="#FFFFFF"
SURFACE_ALT="#F6F8F9"
BORDER="#DDE2E6"
TEXT="#292D31"
MUTED="#666B70"
BRAND="#E67E22"
ACCENT="#A64B0A"  # Accessible orange text against light surfaces.
BLUE="#E67E22"    # Compatibility with older theme consumers.
NAV="#252A30"
SUCCESS="#287348"
WARNING="#85520B"
DANGER="#A52B37"

STYLE = """
QWidget {font-family:'Segoe UI';font-size:13px;color:#292D31;background:#F1F3F5;}
QLabel {background:transparent;}
QLabel#title {font-size:27px;font-weight:700;color:#25292D;}
QLabel#muted {color:#666B70;}
QLabel#section {font-size:15px;font-weight:700;color:#292D31;}
QLabel#eyebrow {font-size:12px;font-weight:600;color:#666B70;}
QFrame#appHeader {background:#252A30;border:0;}
QFrame#appHeader QLabel {color:#EDEFF0;background:transparent;}
QLabel#brandName {font-size:20px;font-weight:750;}
QFrame#appHeader QLabel#headerCaption {font-size:12px;color:#C5C8CC;}
QFrame#appHeader QComboBox {background:#3D4146;color:#FFFFFF;border:1px solid #585D63;}
QFrame#appHeader QComboBox QAbstractItemView {background:#FFFFFF;color:#292D31;}
QLabel#headerVersion {background:#3B444C;color:#D6DDE2;border:1px solid #4A555F;border-radius:6px;padding:5px 9px;font-size:12px;font-weight:650;}
QPushButton#notificationButton {background:#363F47;color:#ECF0F2;border:1px solid #4F5A64;border-radius:7px;padding:8px 13px;font-weight:650;}
QPushButton#notificationButton:hover,QPushButton#notificationButton:checked {background:#46525B;border-color:#677783;}
QPushButton#notificationButton[unread="true"] {background:#E67E22;border-color:#E67E22;color:#232A30;}
QFrame#moduleBar {background:#FFFFFF;border:0;border-bottom:1px solid #DDE2E6;}
QFrame#moduleBar QPushButton {background:transparent;color:#52616C;border:1px solid transparent;border-radius:7px;padding:7px 10px;font-weight:600;text-align:left;}
QFrame#moduleBar QPushButton:hover {background:#F3F5F7;color:#26343D;}
QFrame#moduleBar QPushButton:checked {background:#FEF0E3;color:#94430B;font-weight:700;border:1px solid #F2D0AA;}
QFrame#updateBanner {background:#FFF1E3;border:0;border-bottom:1px solid #F1CDA8;}
QLabel#updateBannerText {color:#86430D;font-weight:650;background:transparent;}
QFrame#card {background:#FFFFFF;border:1px solid #DDE2E6;border-radius:10px;}
QFrame#card QLabel {background:transparent;}
QFrame#card QWidget#cardBody {background:transparent;}
QLabel#metricValue {font-size:30px;font-weight:750;color:#292D31;}
QLabel#metricLabel {font-size:13px;color:#61676C;}
QLabel#metricNote {font-size:11px;color:#666B70;}
QLabel#statusPill {background:#F9E6D6;border:1px solid #E8BE9C;border-radius:4px;color:#87430F;padding:5px 8px;font-size:12px;font-weight:600;}
QPushButton {background:#FFFFFF;color:#32373B;border:1px solid #D1D8DD;border-radius:7px;padding:8px 12px;font-weight:600;}
QPushButton:hover {background:#FAE6D6;border-color:#D6A479;}
QPushButton:pressed {background:#F4D8C2;}
QPushButton:disabled {background:#EDEBE8;color:#858585;border-color:#DAD7D3;}
QPushButton#primary {background:#E67E22;color:#26292D;border:1px solid #CB6817;font-weight:700;}
QPushButton#primary:hover {background:#F09447;}
QPushButton#primary:disabled {background:#ECD6C5;color:#83736A;border-color:#DCC8B8;}
QPushButton#quiet {background:transparent;color:#A64B0A;border:0;text-align:left;padding:6px 2px;}
QPushButton#quiet:hover {color:#743400;}
QLineEdit,QComboBox,QDateEdit,QSpinBox,QDoubleSpinBox,QTextEdit,QPlainTextEdit {
    background:#FFFFFF;color:#292D31;border:1px solid #D1D8DD;border-radius:7px;padding:7px;
    selection-background-color:#F4D8C2;selection-color:#292D31;
}
QLineEdit:focus,QComboBox:focus,QDateEdit:focus,QTextEdit:focus,QPlainTextEdit:focus {border:1px solid #BD681F;}
QLineEdit:disabled,QComboBox:disabled,QDateEdit:disabled {color:#858585;background:#EDEBE8;}
QPlainTextEdit {font-family:Consolas;}
QComboBox QAbstractItemView {background:#FFFFFF;border:1px solid #C9C5C0;selection-background-color:#FAE6D6;selection-color:#292D31;padding:4px;}
QTableWidget,QTreeWidget,QListWidget,QTableView,QTreeView {background:#FFFFFF;color:#292D31;border:1px solid #D5D1CC;border-radius:4px;gridline-color:#E5E1DD;alternate-background-color:#F8F7F5;outline:0;selection-background-color:#FAE6D6;selection-color:#292D31;}
QTableWidget::item:selected,QTreeWidget::item:selected,QListWidget::item:selected,QTableView::item:selected,QTreeView::item:selected {background:#FAE6D6;color:#292D31;}
QHeaderView {background:#EAE7E3;}
QHeaderView::section {background:#EAE7E3;color:#545A60;border:0;border-bottom:1px solid #D5D1CC;padding:9px;font-weight:600;}
QTableCornerButton::section {background:#EAE7E3;border:0;}
QMenu {background:#FFFFFF;color:#292D31;border:1px solid #C9C5C0;padding:5px;}
QMenu::item {padding:8px 22px;}
QMenu::item:selected {background:#FAE6D6;}
QMenu::item:disabled {color:#858585;}
QToolTip {background:#292C30;color:#FFFFFF;border:1px solid #575B60;padding:6px;}
QTabWidget::pane {background:#FFFFFF;border:1px solid #D5D1CC;border-radius:4px;}
QTabBar::tab {background:#F0EEEB;color:#545A60;border:1px solid #D5D1CC;border-radius:4px;padding:8px 13px;margin-right:4px;}
QTabBar::tab:selected {background:#FAE6D6;color:#713608;border-color:#D6A479;font-weight:600;}
QTabBar::tab:hover {background:#F4D8C2;}
QGroupBox {border:1px solid #D5D1CC;border-radius:4px;margin-top:12px;padding-top:10px;}
QGroupBox::title {subcontrol-origin:margin;left:10px;padding:0 4px;color:#545A60;}
QProgressBar {border:0;background:#EAE7E3;border-radius:3px;text-align:center;min-height:10px;max-height:10px;}
QProgressBar::chunk {background:#E67E22;border-radius:3px;}
QScrollArea {border:0;background:transparent;}
QScrollBar:vertical {background:transparent;width:10px;margin:0;}
QScrollBar:horizontal {background:transparent;height:10px;margin:0;}
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {background:#B5BFC6;border-radius:5px;min-width:20px;min-height:20px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical,QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0;height:0;}
QSplitter::handle {background:#D5D1CC;}
QSplitter::handle:hover {background:#E67E22;}
QFrame#workspaceBar {background:#F7F8F9;border-bottom:1px solid #DDE2E6;}
QFrame#workspaceBar QLabel {background:transparent;}
QFrame#projectInspector {background:#FFFFFF;border:1px solid #D5D1CC;border-radius:5px;}
QFrame#projectInspector QLabel {background:transparent;}
QLabel#projectName {font-size:20px;font-weight:700;color:#292D31;}
QLabel#projectCode {font-size:14px;font-weight:700;color:#A64B0A;}
QLabel#stepCurrent {background:#FAE6D6;color:#713608;border:1px solid #D6A479;border-radius:4px;padding:10px;font-weight:700;}
QLabel#stepDone {background:#E0EEE5;color:#287348;border:1px solid #B6D0BE;border-radius:4px;padding:10px;}
QLabel#stepPending {background:#FFFFFF;color:#666B70;border:1px solid #D5D1CC;border-radius:4px;padding:10px;}
QCalendarWidget QWidget {alternate-background-color:#F8F7F5;}
QCalendarWidget QToolButton {color:#292D31;background:#EAE7E3;}
QCalendarWidget QAbstractItemView {selection-background-color:#FAE6D6;selection-color:#292D31;}
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette=QPalette()
    roles={
        QPalette.ColorRole.Window:BG,QPalette.ColorRole.WindowText:TEXT,
        QPalette.ColorRole.Base:SURFACE,QPalette.ColorRole.AlternateBase:SURFACE_ALT,
        QPalette.ColorRole.Text:TEXT,QPalette.ColorRole.Button:SURFACE,
        QPalette.ColorRole.ButtonText:TEXT,QPalette.ColorRole.Highlight:"#FAE6D6",
        QPalette.ColorRole.HighlightedText:TEXT,QPalette.ColorRole.ToolTipBase:NAV,
        QPalette.ColorRole.ToolTipText:"#FFFFFF",QPalette.ColorRole.PlaceholderText:MUTED,
        QPalette.ColorRole.Link:ACCENT,QPalette.ColorRole.Dark:"#A6A19C",
        QPalette.ColorRole.Light:"#FFFFFF",QPalette.ColorRole.Mid:"#D5D1CC",
    }
    for role,color in roles.items():palette.setColor(role,QColor(color))
    for role in (QPalette.ColorRole.Text,QPalette.ColorRole.WindowText,QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled,role,QColor("#858585"))
    app.setPalette(palette);app.setStyleSheet(STYLE);app.setWindowIcon(brand_icon())


def nav_icon(key,light=False):
    """Small consistent monochrome navigation glyphs, drawn at display DPI."""
    from PySide6.QtCore import Qt, QRectF, QPointF
    from PySide6.QtGui import QPixmap, QPainter, QPen, QIcon
    pm=QPixmap(40,40);pm.fill(Qt.GlobalColor.transparent)
    p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(2,2)
    pen=QPen(QColor("#D1D9DE" if light else "#647681"),1.45);pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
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
    elif key=="database":
        p.drawEllipse(QRectF(3,2.5,14,5));line(3,5,3,15);line(17,5,17,15)
        p.drawArc(QRectF(3,7,14,5),180*16,180*16)
        p.drawArc(QRectF(3,12.5,14,5),180*16,180*16)
    elif key=="notification":
        p.drawArc(QRectF(5,3,10,12),0,180*16);line(5,9,5,12);line(15,9,15,12);line(5,12,3,15);line(15,12,17,15);line(3,15,17,15);p.drawArc(QRectF(8,15,4,3),180*16,180*16)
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
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(BRAND))
        p.drawRoundedRect(QRectF(0,0,size,size),size*.10,size*.10)
        p.setPen(QColor("#26292D"));font=QFont("Segoe UI");font.setBold(True);font.setPixelSize(max(7,round(size*.38)))
        p.setFont(font);p.drawText(QRectF(0,0,size,size),Qt.AlignmentFlag.AlignCenter,"eMS")
        p.end();icon.addPixmap(pm)
    return icon

