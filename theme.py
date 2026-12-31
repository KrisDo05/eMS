"""eMS Original industrial orange / graphite design system (KUKA-inspired palette)."""
from PySide6.QtGui import QColor, QPalette

# Design tokens. Legacy color values are translated centrally so every existing
# workspace, delegate and dialog can use the same accessible two-mode palette.
import re

_LIGHT = {
    "#F2F0ED":"#EDF2F6", "#FFFFFF":"#FFFFFF", "#F8F7F5":"#F5F8FA",
    "#D5D1CC":"#D7E1E9", "#292D31":"#172B3E", "#25292D":"#122638",
    "#666B70":"#536B80", "#61676C":"#536B80", "#545A60":"#435C72",
    "#32373B":"#20394C", "#26292D":"#0C2830", "#E67E22":"#12887F",
    "#A64B0A":"#08716B", "#292C30":"#122638", "#383C41":"#182F43",
    "#23262B":"#102234", "#4D5156":"#26465D", "#D6A479":"#8FCBC6",
    "#FAE6D6":"#DDF2EF", "#F4D8C2":"#C9E8E4", "#C9C5C0":"#CBD9E3",
    "#EAE7E3":"#E5EDF3", "#E5E1DD":"#E0E8EE", "#F0EEEB":"#F0F5F8",
    "#EDEBE8":"#E8EDF1", "#858585":"#8292A0", "#DAD7D3":"#D7E1E9",
    "#F9E6D6":"#DDF2EF", "#E8BE9C":"#8FCBC6", "#87430F":"#086D67",
    "#713608":"#086D67", "#743400":"#07544F", "#CB6817":"#08766F",
    "#F09447":"#18A095", "#ECD6C5":"#D4E4E4", "#83736A":"#738B90",
    "#DCC8B8":"#C0D3D7", "#BD681F":"#12887F", "#BBB5AF":"#A8BAC7",
    "#287348":"#21744D", "#85520B":"#925A0A", "#A52B37":"#AD3343",
    "#A6A19C":"#A8BAC7", "#FAE1E3":"#FAE4E7",
}
_DARK = {
    "#F2F0ED":"#111C29", "#FFFFFF":"#1A2A39", "#F8F7F5":"#162533",
    "#D5D1CC":"#344B5D", "#292D31":"#E3EDF4", "#25292D":"#F1F6F9",
    "#666B70":"#ACC1D2", "#61676C":"#ACC1D2", "#545A60":"#B9CBD9",
    "#32373B":"#E1EBF2", "#26292D":"#EAF2F6", "#E67E22":"#42C8BA",
    "#A64B0A":"#72D7CC", "#292C30":"#0D1925", "#383C41":"#0D1925",
    "#23262B":"#304657", "#4D5156":"#253D50", "#D6A479":"#367E7C",
    "#FAE6D6":"#22494D", "#F4D8C2":"#2B5558", "#C9C5C0":"#415A6C",
    "#EAE7E3":"#233748", "#E5E1DD":"#314858", "#F0EEEB":"#182B3B",
    "#EDEBE8":"#22313F", "#858585":"#7C90A0", "#DAD7D3":"#354B5B",
    "#F9E6D6":"#234349", "#E8BE9C":"#367E7C", "#87430F":"#9CE8DF",
    "#713608":"#99E4DB", "#743400":"#B7F1E9", "#CB6817":"#42C8BA",
    "#F09447":"#61D9CB", "#ECD6C5":"#263E46", "#83736A":"#90AAAA",
    "#DCC8B8":"#3B535B", "#BD681F":"#42C8BA", "#BBB5AF":"#486175",
    "#287348":"#75D6A1", "#85520B":"#F5C477", "#A52B37":"#FF95A3",
    "#A6A19C":"#0C1723", "#FAE1E3":"#492B38",
    "#E0EEE5":"#1E4038", "#B6D0BE":"#385F52", "#286345":"#A5E4BD",
    "#E3EEF5":"#28445A", "#295779":"#ABD5EF", "#EDE5F4":"#3D3455",
    "#614584":"#D9C0F6", "#E1E6F7":"#303D61", "#3E518A":"#C1D0FF",
}
# Existing public color names remain light-mode values for compatibility.
BG=_LIGHT["#F2F0ED"]; SURFACE=_LIGHT["#FFFFFF"]; SURFACE_ALT=_LIGHT["#F8F7F5"]
BORDER=_LIGHT["#D5D1CC"]; TEXT=_LIGHT["#292D31"]; MUTED=_LIGHT["#666B70"]
BRAND=_LIGHT["#E67E22"]; ACCENT=_LIGHT["#A64B0A"]; BLUE=BRAND
NAV=_LIGHT["#292C30"]; SUCCESS=_LIGHT["#287348"]; WARNING=_LIGHT["#85520B"]; DANGER=_LIGHT["#A52B37"]
_mode="light"

def appearance():
    return _mode

def themed_color(value):
    key=value.upper()
    if _mode=="dark":
        if key in _DARK:return _DARK[key]
        for old,light in _LIGHT.items():
            if key==light:return _DARK.get(old,light)
    return _LIGHT.get(key,value)

def themed_style(value):
    return re.sub(r"#[0-9a-fA-F]{6}\b",lambda match:themed_color(match.group()),value)

BASE_STYLE = """
QWidget {font-family:'Segoe UI';font-size:13px;color:#292D31;background:#F2F0ED;}
QLabel {background:transparent;}
QLabel#title {font-size:25px;font-weight:700;color:#25292D;}
QLabel#muted {color:#666B70;}
QLabel#section {font-size:15px;font-weight:700;color:#292D31;}
QLabel#eyebrow {font-size:12px;font-weight:600;color:#666B70;}
QFrame#appHeader {background:#292C30;border:0;}
QFrame#appHeader QLabel {color:#EDEFF0;background:transparent;}
QLabel#brandName {font-size:20px;font-weight:750;}
QFrame#appHeader QLabel#headerCaption {font-size:12px;color:#C5C8CC;}
QFrame#appHeader QComboBox {background:#3D4146;color:#FFFFFF;border:1px solid #585D63;}
QFrame#appHeader QComboBox QAbstractItemView {background:#FFFFFF;color:#292D31;}
QFrame#moduleBar {background:#383C41;border:0;border-bottom:1px solid #23262B;}
QFrame#moduleBar QPushButton {background:transparent;color:#E1E3E5;border:0;border-top:3px solid transparent;border-radius:0;padding:7px 12px;font-weight:550;text-align:left;}
QFrame#moduleBar QPushButton:hover {background:#4D5156;color:#FFFFFF;}
QFrame#moduleBar QPushButton:checked {background:#F2F0ED;color:#292D31;font-weight:700;border-top:3px solid #E67E22;}
QFrame#card {background:#FFFFFF;border:1px solid #D5D1CC;border-radius:9px;}
QFrame#card QLabel {background:transparent;}
QFrame#card QWidget#cardBody {background:transparent;}
QLabel#metricValue {font-size:30px;font-weight:750;color:#292D31;}
QLabel#metricLabel {font-size:13px;color:#61676C;}
QLabel#metricNote {font-size:11px;color:#666B70;}
QLabel#statusPill {background:#F9E6D6;border:1px solid #E8BE9C;border-radius:4px;color:#87430F;padding:5px 8px;font-size:12px;font-weight:600;}
QPushButton {background:#FFFFFF;color:#32373B;border:1px solid #C9C5C0;border-radius:4px;padding:8px 12px;font-weight:600;}
QPushButton:hover {background:#FAE6D6;border-color:#D6A479;}
QPushButton:pressed {background:#F4D8C2;}
QPushButton:disabled {background:#EDEBE8;color:#858585;border-color:#DAD7D3;}
QPushButton#primary {background:#E67E22;color:#26292D;border:1px solid #CB6817;font-weight:700;}
QPushButton#primary:hover {background:#F09447;}
QPushButton#primary:disabled {background:#ECD6C5;color:#83736A;border-color:#DCC8B8;}
QPushButton#quiet {background:transparent;color:#A64B0A;border:0;text-align:left;padding:6px 2px;}
QPushButton#quiet:hover {color:#743400;}
QLineEdit,QComboBox,QDateEdit,QSpinBox,QDoubleSpinBox,QTextEdit,QPlainTextEdit {
    background:#FFFFFF;color:#292D31;border:1px solid #C9C5C0;border-radius:4px;padding:7px;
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
QScrollBar::handle:vertical,QScrollBar::handle:horizontal {background:#BBB5AF;border-radius:4px;min-width:20px;min-height:20px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical,QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0;height:0;}
QSplitter::handle {background:#D5D1CC;}
QSplitter::handle:hover {background:#E67E22;}
QFrame#workspaceBar {background:#FFFFFF;border-bottom:1px solid #D5D1CC;}
QFrame#workspaceBar QLabel {background:transparent;}
QFrame#projectInspector {background:#FFFFFF;border:1px solid #D5D1CC;border-radius:9px;}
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


def shell_style():
    # Shell is deliberately dark in both modes; workspace uses selected palette.
    accent=themed_color("#E67E22")
    return """
QFrame#appHeader {background:#14293C;border:0;}
QFrame#appHeader QLabel {color:#EBF4FA;background:transparent;}
QFrame#appHeader QLabel#headerCaption {color:#A9C0D0;font-size:12px;}
QFrame#appHeader QComboBox {background:#223F54;color:#F1F8FC;border:1px solid #456174;padding:6px 9px;}
QFrame#moduleBar {background:#14293C;border:0;border-right:1px solid #304B60;}
QFrame#moduleBar QLabel {background:transparent;color:#90AFC3;}
QFrame#moduleBar QPushButton {background:transparent;color:#D1E1EC;border:0;border-left:3px solid transparent;border-radius:6px;padding:10px;font-weight:550;text-align:left;}
QFrame#moduleBar QPushButton:hover {background:#203E54;color:white;}
QFrame#moduleBar QPushButton:checked {background:#25495A;color:white;border-left:3px solid #42C8BA;font-weight:700;}
QFrame#moduleBar QPushButton:focus {border:1px solid #42C8BA;}
QPushButton#primary {background:"""+accent+""";color:"""+("#092E31" if appearance()=="dark" else "#FFFFFF")+""";border:1px solid """+accent+""";}
QPushButton#primary:hover {background:"""+themed_color("#F09447")+""";}
QPushButton#primary:disabled {color:"""+themed_color("#83736A")+""";background:"""+themed_color("#ECD6C5")+""";border-color:"""+themed_color("#DCC8B8")+""";}
QFrame#card QLabel {background:transparent;}
QFrame#card QFrame#deadlineCard {background:"""+themed_color("#F8F7F5")+""";border:1px solid """+themed_color("#D5D1CC")+""";border-radius:7px;}
QTableWidget::item,QTreeWidget::item {padding:4px 5px;}
QPushButton:focus {border-color:"""+accent+""";}
QToolTip {background:#14293C;color:#FFFFFF;border:1px solid #456174;}
"""

STYLE=themed_style(BASE_STYLE)+shell_style()

def apply_theme(app, mode="light"):
    global _mode
    _mode=mode if mode in ("light","dark") else "light"
    app.setStyle("Fusion")
    palette=QPalette()
    roles={
        QPalette.ColorRole.Window:"#F2F0ED",QPalette.ColorRole.WindowText:"#292D31",
        QPalette.ColorRole.Base:"#FFFFFF",QPalette.ColorRole.AlternateBase:"#F8F7F5",
        QPalette.ColorRole.Text:"#292D31",QPalette.ColorRole.Button:"#FFFFFF",
        QPalette.ColorRole.ButtonText:"#292D31",QPalette.ColorRole.Highlight:"#FAE6D6",
        QPalette.ColorRole.HighlightedText:"#292D31",QPalette.ColorRole.ToolTipBase:"#292C30",
        QPalette.ColorRole.PlaceholderText:"#666B70",QPalette.ColorRole.Link:"#A64B0A",
        QPalette.ColorRole.Dark:"#A6A19C",QPalette.ColorRole.Light:"#FFFFFF",QPalette.ColorRole.Mid:"#D5D1CC",
    }
    for role,color in roles.items():palette.setColor(role,QColor(themed_color(color)))
    palette.setColor(QPalette.ColorRole.ToolTipText,QColor("#FFFFFF"))
    for role in (QPalette.ColorRole.Text,QPalette.ColorRole.WindowText,QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled,role,QColor(themed_color("#858585")))
    app.setPalette(palette);app.setStyleSheet(themed_style(BASE_STYLE)+shell_style());app.setWindowIcon(brand_icon())

def nav_icon(key):
    """Small consistent monochrome navigation glyphs, drawn at display DPI."""
    from PySide6.QtCore import Qt, QRectF, QPointF
    from PySide6.QtGui import QPixmap, QPainter, QPen, QIcon
    pm=QPixmap(40,40);pm.fill(Qt.GlobalColor.transparent)
    p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(2,2)
    pen=QPen(QColor("#B5D2DF"),1.45);pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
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
    """Original engineering-grid monogram, shared by the app and Windows EXE."""
    from PySide6.QtCore import Qt, QRectF
    from PySide6.QtGui import QPixmap, QPainter, QIcon
    icon=QIcon()
    for size in (16,24,32,48,64,128,256):
        pm=QPixmap(size,size);pm.fill(Qt.GlobalColor.transparent)
        p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(size/100,size/100);p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#122638"));p.drawRoundedRect(QRectF(0,0,100,100),19,19)
        p.setBrush(QColor("#F1F7FB"))
        for x,y,w,h in ((22,24,12,52),(22,24,33,12),(22,44,29,12),(22,64,33,12)):
            p.drawRoundedRect(QRectF(x,y,w,h),2,2)
        p.setBrush(QColor("#42C8BA"))
        for x,y,w,h in ((64,24,14,14),(64,44,14,32)):
            p.drawRoundedRect(QRectF(x,y,w,h),3,3)
        p.end();icon.addPixmap(pm)
    return icon
