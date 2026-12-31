"""Software library, editable nested folder templates, and project selector."""
from theme import themed_style, themed_color

from pathlib import Path
import json
import unicodedata
from PySide6.QtCore import Qt,QUrl,Signal,QSize,QRectF
from PySide6.QtGui import QDesktopServices,QBrush,QColor,QPainter,QPen,QFont,QFontMetrics,QTextLayout,QTextOption
from PySide6.QtWidgets import (
    QWidget,QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QPlainTextEdit,
    QPushButton,QComboBox,QTreeWidget,QTreeWidgetItem,QTableWidget,QTableWidgetItem,
    QHeaderView,QAbstractItemView,QSplitter,QMessageBox,QFileDialog,QTabBar,
    QListWidget,QListWidgetItem,QListView,QStyledItemDelegate,QStyle,QFrame,QInputDialog
)
from i18n import tr
from software_catalog import tool_kind
from software_core import (TARGETS,TEAMS,INFO,Template,Selection,normalize_templates,
    normalize_selections,load_library,save_library,serialize,decode,default_templates,
    list_environments,add_environments,plan,checked_root,version_group,update_environment_version)

ROLE=Qt.ItemDataRole.UserRole
CHECKED=Qt.CheckState.Checked
UNCHECKED=Qt.CheckState.Unchecked
READ_ONLY=Qt.ItemFlag.ItemIsSelectable|Qt.ItemFlag.ItemIsEnabled

def caption(text,title=False):
    label=QLabel(tr(text));label.setWordWrap(True);label.setTextFormat(Qt.TextFormat.PlainText)
    label.setObjectName("title" if title else "muted");return label

def button(text,fn,primary=False):
    b=QPushButton(tr(text));b.clicked.connect(fn)
    if primary:b.setObjectName("primary")
    return b

# Stable target identifiers remain unchanged on disk. These labels are UI only.
TEAM_NAMES = {"SIM":"Simulation", "LAYOUT":"Layout", "MEC":"Mechanical", "ELE":"Electrical", "PROG":"Programming"}
AREA_NAMES = {
    "SIM":"Simulation", "LAYOUT / 2D":"2D", "LAYOUT / 3D":"3D",
    "MEC / 3D":"3D", "MEC / 2D":"2D", "MEC / Fluid Power":"Fluid Power",
    "ELE / Design":"Design",
    "PROG / PLC":"PLC", "PROG / HMI":"HMI", "PROG / Robot":"Robot",
    "PROG / SCADA":"SCADA", "PROG / Vision":"Vision", "PROG / AGV-AMR":"AGV/AMR",
}
TARGET_ORDER = {target:i for i,target in enumerate(TARGETS)}
def team_label(team):
    return team+" · "+tr(TEAM_NAMES[team])
def area_label(target):
    return tr(AREA_NAMES[target])
def target_team(target):
    return target.split(" / ")[0]
def template_order(template):
    return (TARGET_ORDER[template.target],template.software.casefold())

def search_text(value):
    value=unicodedata.normalize("NFKD",value.casefold())
    return "".join(c for c in value if not unicodedata.combining(c)).replace("đ","d")

def template_matches(template,query):
    kind=tool_kind(template)
    haystack=search_text(" ".join((template.software,template.folder,template.description,
        tr(template.description),kind,tr(kind))))
    return all(token in haystack for token in search_text(query).split())


SECTION_STYLE = """
QTabBar#softwareTeamTabs::tab {
    background: #F2F0ED; color: #666B70; border: 1px solid #D5D1CC;
    border-radius: 7px; padding: 10px 14px; margin-right: 5px; font-weight: 600;
}
QTabBar#softwareTeamTabs::tab:selected {background:#FAE6D6;color:#292D31;border-color:#FAE6D6;}
QTabBar#softwareTeamTabs::tab:!selected:hover {background:#FAE6D6;}
QTabBar#softwareAreaTabs::tab {
    background:#FFFFFF; color:#666B70; border:1px solid #D5D1CC;
    border-radius: 6px; padding: 8px 12px; margin-right:5px;
}
QTabBar#softwareAreaTabs::tab:selected {background:#FAE6D6;color:#292D31;border-color:#D6A479;font-weight:600;}
QTabBar#softwareAreaTabs::tab:!selected:hover {background:#FAE6D6;}
"""

class SoftwareSections(QWidget):
    """Two-level team / discipline navigator. Selections belong to the dialog,
    not the visible tabs, so navigation never drops checked software."""
    changed=Signal()
    def __init__(self,parent=None,selection_mode=False):
        super().__init__(parent);self.selection_mode=selection_mode
        self._counts={};self._chosen={};self._last={};self._kinds={};self._last_kind={}
        self.setStyleSheet(themed_style(SECTION_STYLE))
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(8)
        self.team_tabs=QTabBar();self.team_tabs.setObjectName("softwareTeamTabs")
        self.team_tabs.setAccessibleName(tr("Engineering team"));self.team_tabs.setExpanding(False);self.team_tabs.setDrawBase(False)
        self.team_tabs.setUsesScrollButtons(True);self.team_tabs.setElideMode(Qt.TextElideMode.ElideNone)
        for team in TEAMS:
            i=self.team_tabs.addTab(team_label(team));self.team_tabs.setTabData(i,team)
        layout.addWidget(self.team_tabs)
        self.area_tabs=QTabBar();self.area_tabs.setObjectName("softwareAreaTabs")
        self.area_tabs.setAccessibleName(tr("Software area"));self.area_tabs.setExpanding(False);self.area_tabs.setDrawBase(False)
        self.area_tabs.setUsesScrollButtons(True);self.area_tabs.setElideMode(Qt.TextElideMode.ElideNone)
        layout.addWidget(self.area_tabs)
        row=QHBoxLayout();row.setSpacing(8)
        self.kind_combo=QComboBox();self.kind_combo.setAccessibleName(tr("Tool type"))
        self.kind_combo.setMinimumWidth(215);self.kind_combo.setMaximumWidth(335)
        row.addWidget(self.kind_combo)
        self.search=QLineEdit();self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText(tr("Search software, vendor or tool type..."))
        self.search.setAccessibleName(tr("Search software, vendor or tool type..."))
        row.addWidget(self.search,1)
        layout.addLayout(row)
        self.team_tabs.currentChanged.connect(self._team_changed)
        self.area_tabs.currentChanged.connect(self._area_changed)
        self.kind_combo.currentIndexChanged.connect(self._kind_changed)
        self._team_changed()

    def team(self):
        return self.team_tabs.tabData(self.team_tabs.currentIndex())
    def target(self):
        return self.area_tabs.tabData(self.area_tabs.currentIndex())
    def kind(self):
        return self.kind_combo.currentData()
    def reset_kind(self):
        self.kind_combo.setCurrentIndex(0)
    def matches(self,template):
        return (self.target()==template.target and
                (not self.kind() or self.kind()==tool_kind(template)) and
                template_matches(template,self.search.text()))
    def _sync_kinds(self):
        target=self.target()
        kinds=self._kinds.get(target,{})
        self.kind_combo.blockSignals(True);self.kind_combo.clear()
        self.kind_combo.addItem(tr("All tool types"),None)
        for kind,count in sorted(kinds.items(),key=lambda kv:tr(kv[0]).casefold()):
            self.kind_combo.addItem(f"{tr(kind)} ({count})",kind)
        index=self.kind_combo.findData(self._last_kind.get(target))
        self.kind_combo.setCurrentIndex(max(0,index));self.kind_combo.blockSignals(False)
    def _kind_changed(self,*_):
        if self.target():self._last_kind[self.target()]=self.kind()
        self.changed.emit()
    def _team_changed(self,*_):
        team=self.team();self.area_tabs.blockSignals(True)
        while self.area_tabs.count():self.area_tabs.removeTab(0)
        for target in TARGETS:
            if target_team(target)==team:
                i=self.area_tabs.addTab(area_label(target));self.area_tabs.setTabData(i,target)
        current=self._last.get(team)
        index=next((i for i in range(self.area_tabs.count()) if self.area_tabs.tabData(i)==current),0)
        self.area_tabs.setCurrentIndex(index);self.area_tabs.blockSignals(False)
        self.area_tabs.setVisible(self.area_tabs.count()>1)
        if self.target():self._last[team]=self.target()
        self._labels();self._sync_kinds();self.changed.emit()
    def _area_changed(self,*_):
        if self.target():self._last[self.team()]=self.target()
        self._sync_kinds();self.changed.emit()
    def choose(self,target):
        """Select a stable target, even if the library contains no templates."""
        team=target_team(target)
        for i in range(self.team_tabs.count()):
            if self.team_tabs.tabData(i)==team:self.team_tabs.setCurrentIndex(i);break
        for i in range(self.area_tabs.count()):
            if self.area_tabs.tabData(i)==target:self.area_tabs.setCurrentIndex(i);break
    def update_counts(self,templates,selected_keys=()):
        chosen=set(selected_keys);self._counts={target:0 for target in TARGETS};self._chosen={target:0 for target in TARGETS};self._kinds={target:{} for target in TARGETS}
        for t in templates:
            self._counts[t.target]+=1
            kind=tool_kind(t);counts=self._kinds[t.target];counts[kind]=counts.get(kind,0)+1
            if t.key in chosen:self._chosen[t.target]+=1
        self._labels();self._sync_kinds()
    def _labels(self):
        for i in range(self.team_tabs.count()):
            team=self.team_tabs.tabData(i)
            targets=[t for t in TARGETS if target_team(t)==team]
            count=sum(self._counts.get(t,0) for t in targets)
            selected=sum(self._chosen.get(t,0) for t in targets)
            suffix=f" ({selected}/{count})" if self.selection_mode else ""
            self.team_tabs.setTabText(i,team_label(team)+suffix)
            self.team_tabs.setTabToolTip(i,tr("{count} software templates",count=count))
        for i in range(self.area_tabs.count()):
            target=self.area_tabs.tabData(i)
            count=self._counts.get(target,0);selected=self._chosen.get(target,0)
            suffix=f" ({selected}/{count})" if self.selection_mode else f" ({count})"
            self.area_tabs.setTabText(i,area_label(target)+suffix)
            self.area_tabs.setTabToolTip(i,"/".join(TARGETS[target]))

def preview_node(parent,template,version=None,path=None,short=False):
    destination=str(path or template.relative).replace("\\","/")
    root=QTreeWidgetItem(parent,[Path(path or template.relative).name if short else destination])
    root.setToolTip(0,destination)
    info=QTreeWidgetItem(root,[INFO])
    if version is not None:
        status=tr("Version")+": "+(version or tr("Unspecified version"))
        info.setToolTip(0,status);root.setToolTip(0,destination+"\n"+status)
    nodes={():root}
    for rel in template.folders:
        parts=tuple(rel.split("/"))
        for i,name in enumerate(parts,1):
            if parts[:i] not in nodes:
                nodes[parts[:i]]=QTreeWidgetItem(nodes[parts[:i-1]],[name])
    root.setExpanded(True)
    for item in nodes.values():item.setExpanded(True)
    return root

def section_node(parent,label,level=0):
    node=QTreeWidgetItem(parent,[label])
    font=node.font(0);font.setBold(True);node.setFont(0,font)
    node.setForeground(0,QBrush(QColor(themed_color("#A64B0A" if level==0 else "#A64B0A"))))
    node.setBackground(0,QBrush(QColor(themed_color("#FAE6D6" if level==0 else "#F8F7F5"))))
    node.setExpanded(True)
    return node

def grouped_preview(tree,rows):
    """rows: (template, version, project-relative destination)."""
    expanded=set()
    def remember(item):
        key=item.data(0,ROLE)
        if key and item.isExpanded():expanded.add(key)
        for i in range(item.childCount()):remember(item.child(i))
    for i in range(tree.topLevelItemCount()):remember(tree.topLevelItem(i))
    tree.clear();teams={};areas={}
    for template,version,path in sorted(rows,key=lambda row:template_order(row[0])):
        team=template.team;target=template.target
        if team not in teams:teams[team]=section_node(tree,team_label(team))
        if target not in areas:
            group_path=str(Path(path).parent).replace("\\","/")
            if target=="SIM":
                areas[target]=teams[team]
            else:
                areas[target]=section_node(teams[team],area_label(target)+" · "+Path(path).parent.name,1)
                areas[target].setToolTip(0,group_path)
        item=preview_node(areas[target],template,version,path,short=True)
        key=template.target+"|"+template.folder.casefold()
        item.setData(0,ROLE,key)
        item.setExpanded(key in expanded)
    # Keep group headings open, but show only software names by default.
    for node in teams.values():node.setExpanded(True)
    for node in areas.values():node.setExpanded(True)

def table_setup(table,headers):
    table.setColumnCount(len(headers));table.setHorizontalHeaderLabels([tr(s) for s in headers])
    table.setAlternatingRowColors(True);table.verticalHeader().hide()
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

class TemplateEditor(QDialog):
    def __init__(self,parent,template=None):
        super().__init__(parent);self.result=None;self.resize(1020,680)
        self.setWindowTitle(tr("Edit software template" if template else "Add software template"))
        outer=QVBoxLayout(self)
        outer.addWidget(caption("Edit software template" if template else "Add software template",True))
        form=QFormLayout()
        self.name=QLineEdit(template.software if template else "")
        self.target=QComboBox()
        for target,parts in TARGETS.items():self.target.addItem(target+"  •  "+"/".join(parts),target)
        if template:self.target.setCurrentIndex(self.target.findData(template.target))
        self.folder=QLineEdit(template.folder if template else "")
        self.folder.setPlaceholderText("Inventor")
        self.description=QLineEdit(template.description if template else "")
        self.description.setMaxLength(500)
        form.addRow(tr("Software"),self.name);form.addRow(tr("Team destination"),self.target)
        form.addRow(tr("Folder name"),self.folder);form.addRow(tr("Description"),self.description)
        outer.addLayout(form)
        outer.addWidget(caption("One folder path per line. Use / to create subfolders. Leave empty for a native-project folder only."))
        split=QSplitter();outer.addWidget(split,1)
        self.paths=QPlainTextEdit("\n".join(template.folders) if template else "")
        self.paths.setPlaceholderText("Project\nLibrary/Parts\nLibrary/Assemblies\nBackup")
        split.addWidget(self.paths)
        self.preview=QTreeWidget();self.preview.setHeaderLabels([tr("Folder preview")]);split.addWidget(self.preview);split.setSizes([470,510])
        self.issue=caption("");self.issue.hide();outer.addWidget(self.issue)
        row=QHBoxLayout();row.addStretch();row.addWidget(button("Cancel",self.reject));self.save_button=button("Save template",self.apply,True);row.addWidget(self.save_button);outer.addLayout(row)
        for field in (self.name,self.folder,self.description):field.textChanged.connect(self.refresh)
        self.target.currentIndexChanged.connect(self.refresh);self.paths.textChanged.connect(self.refresh)
        self.refresh()

    def template(self):
        return Template(self.name.text().strip(),self.target.currentData(),self.folder.text().strip(),
            tuple(s.strip() for s in self.paths.toPlainText().splitlines() if s.strip()),self.description.text()).validate()

    def refresh(self,*_):
        self.preview.clear();self.issue.clear()
        try:
            t=self.template();preview_node(self.preview,t);self.save_button.setEnabled(True)
        except ValueError as exc:
            self.issue.setText(tr(str(exc)));self.save_button.setEnabled(False)

    def apply(self):
        try:self.result=self.template();self.accept()
        except ValueError as exc:self.issue.setText(tr(str(exc)))

LIBRARY_STYLE = """
QWidget#softwareLibrary {background:#F2F0ED;}
QListWidget#softwareCards {background:transparent;border:0;outline:0;}
QListWidget#softwareCards::item {background:transparent;border:0;}
QFrame#softwareDetail {background:#FFFFFF;border:1px solid #D5D1CC;border-radius:14px;}
QFrame#softwareDetail QLabel {background:transparent;}
QLabel#softwareAreaCaption {color:#A64B0A;font-size:12px;font-weight:700;}
QLabel#softwareName {font-size:23px;font-weight:700;color:#292D31;}
QLabel#softwarePath {color:#666B70;background:#F8F7F5;border:1px solid #D5D1CC;border-radius:7px;padding:9px;font-size:12px;}
QTreeWidget#softwareTree {border:0;background:#FFFFFF;outline:0;}
QTreeWidget#softwareTree::item {padding:3px 0px;}
QTreeWidget#softwareTree::item:selected {background:#FAE6D6;color:#A64B0A;}
QPushButton#softwareDelete {background:transparent;border:0;color:#A52B37;padding:7px;}
QPushButton#softwareDelete:hover {background:#FAE1E3;}
QPushButton:disabled {background:#EDEBE8;color:#858585;border-color:#DAD7D3;}
QPushButton#primary:disabled {background:#F2F0ED;color:#858585;}
QPushButton#softwareDelete:disabled {background:transparent;color:#858585;}
QSplitter::handle {background:transparent;}
QScrollBar:vertical {background:transparent;width:9px;margin:0;}
QScrollBar::handle:vertical {background:#BBB5AF;border-radius:4px;min-height:30px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent;}
"""
BADGE_COLORS = {"SIM":("#E0EEE5","#286345"),"LAYOUT":("#E3EEF5","#295779"),
    "MEC":("#EDE5F4","#614584"),"ELE":("#F9E6D6","#87430F"),"PROG":("#E1E6F7","#3E518A")}

def monogram(name):
    words=name.split()
    if len(words)==1:return name[:3].upper()
    if len(words[0])<=3:return words[0].upper()
    return "".join(w[0] for w in words[:2]).upper()

class SoftwareTileDelegate(QStyledItemDelegate):
    """Paint compact cards; native list view retains keyboard and accessibility."""
    def sizeHint(self,option,index):
        cell=self.parent().gridSize()
        return QSize(cell.width(),cell.height())

    def paint(self,painter,option,index):
        painter.save();painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(option.rect).adjusted(4,4,-5,-5)
        selected=bool(option.state & QStyle.StateFlag.State_Selected)
        hover=bool(option.state & QStyle.StateFlag.State_MouseOver)
        focus=bool(option.state & QStyle.StateFlag.State_HasFocus)
        panel="#FAE6D6" if selected else ("#FAE6D6" if hover else "#FFFFFF")
        border="#E67E22" if selected else ("#D6A479" if hover else "#D5D1CC")
        painter.setPen(QPen(QColor(themed_color(border)),1.6 if selected else 1))
        painter.setBrush(QColor(themed_color(panel)));painter.drawRoundedRect(rect,12,12)
        name=index.data(Qt.ItemDataRole.DisplayRole)
        team=index.data(ROLE+1);background,foreground=BADGE_COLORS.get(team,("#EAE7E3","#545A60"))
        badge=QRectF(rect.left()+13,rect.top()+10,40,30)
        painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor(themed_color(background)));painter.drawRoundedRect(badge,8,8)
        f=QFont(option.font);f.setPixelSize(12);f.setBold(True);painter.setFont(f)
        painter.setPen(QColor(themed_color(foreground)))
        painter.drawText(badge,Qt.AlignmentFlag.AlignCenter,monogram(name))
        if selected:
            dot=QRectF(rect.right()-22,rect.top()+15,9,9)
            painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor(themed_color("#E67E22")));painter.drawEllipse(dot)
        name_rect=QRectF(rect.left()+13,rect.top()+47,rect.width()-26,rect.height()-51)
        f.setPixelSize(13);f.setBold(True);painter.setFont(f);painter.setPen(QColor(themed_color("#292D31")))
        layout=QTextLayout(name,f)
        opt=QTextOption();opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere);layout.setTextOption(opt)
        layout.beginLayout();lines=[];height=0.
        while True:
            line=layout.createLine()
            if not line.isValid():break
            line.setLineWidth(name_rect.width())
            if height+line.height()>name_rect.height():break
            lines.append((line.textStart(),line.textLength(),height,line.height()))
            height+=line.height()
        layout.endLayout()
        for i,(start,length,y,h) in enumerate(lines):
            value=name[start:start+length].strip()
            if i==len(lines)-1 and start+length<len(name):
                value=QFontMetrics(f).elidedText(name[start:],Qt.TextElideMode.ElideRight,int(name_rect.width()))
            painter.drawText(QRectF(name_rect.left(),name_rect.top()+y,name_rect.width(),h),
                             Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,value)
        if focus:
            painter.setBrush(Qt.BrushStyle.NoBrush);painter.setPen(QPen(QColor(themed_color("#E67E22")),1,Qt.PenStyle.DotLine))
            painter.drawRoundedRect(rect.adjusted(3,3,-3,-3),9,9)
        painter.restore()

class SoftwareCards(QListWidget):
    def __init__(self):
        super().__init__();self.setObjectName("softwareCards")
        self.setAccessibleName(tr("Software Library"))
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setFlow(QListView.Flow.LeftToRight);self.setWrapping(True)
        self.setMovement(QListView.Movement.Static);self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True);self.setSpacing(0);self.setMouseTracking(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setItemDelegate(SoftwareTileDelegate(self))
        self.setGridSize(QSize(166,116));self.setMinimumWidth(200)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        width=max(1,self.viewport().width())
        columns=max(1,min(5,width//155))
        size=QSize(width//columns,116)
        if size!=self.gridSize():self.setGridSize(size)

class SoftwareLibraryPage(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);self.templates=[];self.load_ok=False
        self.setObjectName("softwareLibrary");self.setStyleSheet(themed_style(LIBRARY_STYLE))
        outer=QVBoxLayout(self);outer.setContentsMargins(26,24,26,20);outer.setSpacing(12)
        head=QHBoxLayout();head.setSpacing(12)
        title_col=QVBoxLayout();title_col.setSpacing(3)
        title_col.addWidget(caption("Software Library",True))
        title_col.addWidget(caption("Manage reusable software folder templates for every engineering team. Changes apply to future selections only."))
        head.addLayout(title_col,1)
        self.add_button=button("+ Add software",self.add,True);head.addWidget(self.add_button,0,Qt.AlignmentFlag.AlignTop)
        outer.addLayout(head)
        self.sections=SoftwareSections(self);outer.addWidget(self.sections)
        self.search=self.sections.search
        split=QSplitter();split.setHandleWidth(9);split.setChildrenCollapsible(False);outer.addWidget(split,1)
        left=QWidget();layout=QVBoxLayout(left);layout.setContentsMargins(0,0,0,0);layout.setSpacing(4)
        self.count=caption("");layout.addWidget(self.count)
        self.cards=SoftwareCards();layout.addWidget(self.cards,1)
        self.empty=caption("No matching software in this area.");self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty,1);self.empty.hide()
        split.addWidget(left)
        right=QFrame();right.setObjectName("softwareDetail");right.setMinimumWidth(280)
        r=QVBoxLayout(right);r.setContentsMargins(18,17,18,14);r.setSpacing(10)
        self.area=caption("");self.area.setObjectName("softwareAreaCaption");r.addWidget(self.area)
        self.selected=caption("",True);self.selected.setObjectName("softwareName");r.addWidget(self.selected)
        self.description=caption("");r.addWidget(self.description)
        self.destination=caption("");self.destination.setObjectName("softwarePath");self.destination.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);r.addWidget(self.destination)
        tree_title=caption("Folder structure");tree_title.setStyleSheet(themed_style("font-weight:700;color:#292D31;"));r.addWidget(tree_title)
        self.tree=QTreeWidget();self.tree.setObjectName("softwareTree");self.tree.setHeaderHidden(True)
        self.tree.setIndentation(16);self.tree.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.tree.header().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setStretchLastSection(False);r.addWidget(self.tree,1)
        self.edit_button=button("Edit template",self.edit,True);r.addWidget(self.edit_button)
        self.delete_button=button("Remove template",self.remove);self.delete_button.setObjectName("softwareDelete");r.addWidget(self.delete_button)
        split.addWidget(right);split.setStretchFactor(0,2);split.setStretchFactor(1,1);split.setSizes([660,340])
        actions=QHBoxLayout();actions.setSpacing(8)
        self.import_button=button("Import library",self.import_library);actions.addWidget(self.import_button)
        self.export_button=button("Export library",self.export_library);actions.addWidget(self.export_button)
        self.reload_button=button("Refresh",self.reload);actions.addWidget(self.reload_button)
        self.status=caption("");actions.addWidget(self.status,1)
        outer.addLayout(actions)
        self.sections.changed.connect(self.filter);self.search.textChanged.connect(self.filter)
        self.cards.currentItemChanged.connect(self.show_selected);self.cards.itemDoubleClicked.connect(lambda *_:self.edit())
        self.reload()

    def reload(self,*_):
        selected=self.current();key=selected.key if selected else None
        try:self.templates=load_library();self.load_ok=True;self.status.clear()
        except (OSError,ValueError) as exc:
            self.templates=[];self.load_ok=False;self.status.setText(tr("Library could not be read; existing data was not changed.")+" "+tr(str(exc)))
        self.populate(key,restore_area=False)

    def populate(self,key=None,restore_area=True):
        self.templates.sort(key=template_order)
        self.sections.update_counts(self.templates)
        for b in (self.add_button,self.import_button,self.export_button):b.setEnabled(self.load_ok)
        if key and restore_area:
            chosen=next((t for t in self.templates if t.key==key),None)
            if chosen:
                self.search.clear();self.sections.choose(chosen.target);self.sections.reset_kind()
        self.filter(key=key)

    def visible_templates(self):
        return [t for t in self.templates if self.sections.matches(t)]

    def filter(self,*_,key=None):
        old=self.current()
        if key is None and old:key=old.key
        visible=self.visible_templates()
        self.cards.blockSignals(True);self.cards.clear()
        selected=0
        for i,t in enumerate(visible):
            item=QListWidgetItem(t.software);item.setData(ROLE,t);item.setData(ROLE+1,t.team)
            item.setToolTip(t.software+"\n"+tr(tool_kind(t))+"\n"+str(t.relative).replace("\\","/"));self.cards.addItem(item)
            if t.key==key:selected=i
        if visible:self.cards.setCurrentRow(selected)
        self.cards.blockSignals(False)
        self.cards.setVisible(bool(visible));self.empty.setVisible(not visible)
        self.count.setText(tr("{shown} in this area · {total} in library",shown=len(visible),total=len(self.templates)))
        self.show_selected()

    def current(self):
        item=self.cards.currentItem()
        return item.data(ROLE) if item else None

    def show_selected(self,*_):
        self.tree.clear();t=self.current()
        target=self.sections.target()
        self.area.setText((team_label(target_team(target)) if target=="SIM" else team_label(target_team(target))+"  /  "+area_label(target)) if target else "")
        for b in (self.edit_button,self.delete_button):b.setEnabled(bool(t and self.load_ok))
        self.destination.setVisible(bool(t))
        if not t:
            self.selected.setText(tr("Select a software template"));self.destination.clear();self.description.clear();return
        self.selected.setText(t.software)
        self.area.setText(self.area.text()+"  ·  "+tr(tool_kind(t)))
        self.destination.setText(str(t.relative).replace("\\","/"))
        self.description.setText(tr(t.description) if t.description else "")
        root=preview_node(self.tree,t,short=True)
        folder_icon=self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon)
        file_icon=self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)
        def decorate(node):
            node.setIcon(0,file_icon if node.text(0)==INFO else folder_icon)
            for i in range(node.childCount()):decorate(node.child(i))
        decorate(root);font=root.font(0);font.setBold(True);root.setFont(0,font)

    def commit(self,new,key=None):
        try:
            new=normalize_templates(new);save_library(new);self.templates=new;self.populate(key);self.status.setText(tr("Software library saved. Existing projects are unchanged."))
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

    def add(self):
        dialog=TemplateEditor(self)
        target=self.sections.target()
        if target:dialog.target.setCurrentIndex(dialog.target.findData(target))
        if dialog.exec():self.commit(self.templates+[dialog.result],dialog.result.key)

    def edit(self):
        t=self.current()
        if not t:return
        dialog=TemplateEditor(self,t)
        if dialog.exec():self.commit([dialog.result if x.key==t.key else x for x in self.templates],dialog.result.key)

    def remove(self):
        t=self.current()
        if not t:return
        if QMessageBox.question(self,"eMS",tr("Remove this template from the library? Existing project folders will not be deleted."))==QMessageBox.StandardButton.Yes:
            self.commit([x for x in self.templates if x.key!=t.key])

    def export_library(self):
        path,_=QFileDialog.getSaveFileName(self,tr("Export library"),"eMS_Software_Library.json","JSON (*.json)")
        if not path:return
        try:
            Path(path).write_text(json.dumps(serialize(self.templates),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            self.status.setText(tr("Software library exported."))
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

    def import_library(self):
        path,_=QFileDialog.getOpenFileName(self,tr("Import library"),"","JSON (*.json)")
        if not path:return
        try:
            incoming=decode(json.loads(Path(path).read_text(encoding="utf-8")))
            keys={x.key for x in self.templates}
            names={(x.target,x.software.casefold()) for x in self.templates}
            additions=[x for x in incoming if x.key not in keys and (x.target,x.software.casefold()) not in names]
            if QMessageBox.question(self,"eMS",tr("Import {count} new templates? Matching library entries will be kept unchanged.",count=len(additions)))==QMessageBox.StandardButton.Yes:
                self.commit(self.templates+additions)
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

class SoftwareDialog(QDialog):
    def __init__(self,parent,selected=(),project=None):
        super().__init__(parent);self.project=Path(project) if project is not None else None
        self.templates=load_library();self.entries=normalize_selections(selected);self.resize(1180,720)
        self.setWindowTitle(tr("Project Software"))
        outer=QVBoxLayout(self);outer.addWidget(caption("Project Software",True))
        outer.addWidget(caption("Tick the required software. Versions are optional and can be recorded later in the project."))
        self.sections=SoftwareSections(self,selection_mode=True);outer.addWidget(self.sections)
        self.search=self.sections.search
        split=QSplitter();outer.addWidget(split,1)
        self.table=QTableWidget(0,2);table_setup(self.table,("Use","Software"))
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        list_panel=QWidget();list_layout=QVBoxLayout(list_panel);list_layout.setContentsMargins(0,0,0,0)
        list_layout.addWidget(self.table,1);self.filter_status=caption("");self.filter_status.hide();list_layout.addWidget(self.filter_status)
        split.addWidget(list_panel)
        self.preview=QTreeWidget();self.preview.setHeaderLabels([tr("Selected folder preview")])
        self.preview.header().setStretchLastSection(True)
        split.addWidget(self.preview);split.setSizes([690,480])
        self.existing=QTreeWidget()
        if self.project is not None:
            existing_header=QHBoxLayout()
            existing_header.addWidget(caption("Existing software folders"),1)
            self.version_button=button("Update version (optional)",self.edit_version)
            self.version_button.setEnabled(False);existing_header.addWidget(self.version_button)
            outer.addLayout(existing_header)
            self.existing.setHeaderLabels([tr("Software"),tr("Version"),tr("Folder")])
            self.existing.setColumnWidth(0,250);self.existing.setColumnWidth(1,120)
            self.existing.setMaximumHeight(180);outer.addWidget(self.existing)
            self.existing.itemDoubleClicked.connect(self.open_existing)
            self.existing.currentItemChanged.connect(self.update_version_button)
        self.issue=caption("");self.issue.hide();outer.addWidget(self.issue)
        row=QHBoxLayout();self.count=caption("");row.addWidget(self.count,1)
        row.addWidget(button("Cancel" if self.project is None else "Close",self.reject))
        self.apply_button=button("Use selected software" if self.project is None else "Create selected software folders",self.apply,True)
        row.addWidget(self.apply_button);outer.addLayout(row)
        self.table.itemChanged.connect(self.on_change);self.sections.changed.connect(self.filter);self.search.textChanged.connect(self.filter)
        self.populate();self.refresh_existing()
        if self.entries:self.sections.choose(self.entries[0].template.target)

    def populate(self):
        chosen={s.template.key:s for s in self.entries}
        self.versions={key:s.version for key,s in chosen.items()}
        # Keep selected snapshots even if another library edit removed an entry.
        self.templates=[chosen[t.key].template if t.key in chosen else t for t in self.templates]
        known={t.key for t in self.templates}
        self.templates.extend(s.template for s in self.entries if s.template.key not in known)
        self.templates.sort(key=template_order)
        self.table.blockSignals(True);self.table.setRowCount(0)
        for i,t in enumerate(self.templates):
            self.table.insertRow(i)
            check=QTableWidgetItem();check.setFlags(READ_ONLY|Qt.ItemFlag.ItemIsUserCheckable)
            check.setCheckState(CHECKED if t.key in chosen else UNCHECKED);self.table.setItem(i,0,check)
            item=QTableWidgetItem(t.software);item.setFlags(READ_ONLY);item.setToolTip(tr(tool_kind(t))+"\n"+tr(t.description));self.table.setItem(i,1,item)
        self.table.blockSignals(False);self.update_preview();self.filter()

    def filter(self,*_):
        visible=0
        for i,t in enumerate(self.templates):
            show=self.sections.matches(t)
            self.table.setRowHidden(i,not show)
            visible+=int(show)
        self.filter_status.setText(tr("No matching software in this area."))
        self.filter_status.setVisible(not visible)

    def on_change(self,item):
        self.update_preview()

    def selection(self):
        return normalize_selections([Selection(t,self.versions.get(t.key,""))
            for i,t in enumerate(self.templates) if self.table.item(i,0).checkState()==CHECKED])

    def update_preview(self):
        self.issue.clear();self.issue.hide()
        raw=[(t,self.versions.get(t.key,"")) for i,t in enumerate(self.templates)
            if self.table.item(i,0).checkState()==CHECKED]
        self.sections.update_counts(self.templates,[t.key for t,_ in raw])
        self.count.setText(tr("{count} software templates selected",count=len(raw)))
        rows=[]
        try:
            selections=self.selection()
            if self.project is not None and selections:
                results=plan(self.project,selections)
                rows=[(s.template,s.version,path.relative_to(self.project)) for s,path in results]
            else:
                rows=[(s.template,s.version,s.template.relative) for s in selections]
            self.apply_button.setEnabled(bool(selections) or self.project is None)
        except (OSError,ValueError) as exc:
            self.issue.setText(tr(str(exc)));self.issue.show();self.apply_button.setEnabled(False)
            # Keep selections visible if a real path or metadata conflict occurs.
            for t,version in raw:
                try:
                    path=t.relative if self.project is None else checked_root(self.project,t.target).relative_to(self.project)/t.root_name
                    rows.append((t,version,path))
                except (OSError,ValueError):continue
        grouped_preview(self.preview,rows)

    def refresh_existing(self):
        if self.project is None:return
        self.existing.clear();teams={};areas={}
        rows=sorted(list_environments(self.project),key=lambda row:template_order(row[0].template))
        for s,path in rows:
            t=s.template
            if t.team not in teams:teams[t.team]=section_node(self.existing,team_label(t.team))
            if t.target not in areas:
                areas[t.target]=teams[t.team] if t.target=="SIM" else section_node(teams[t.team],area_label(t.target),1)
            item=QTreeWidgetItem(areas[t.target],[t.software,s.version or tr("Unspecified version"),str(path.relative_to(self.project))]);item.setData(0,ROLE,str(path))
            if not s.version:item.setForeground(1,QBrush(QColor(themed_color("#666B70"))))
        self.existing.expandAll()

    def update_version_button(self,item,*_):
        self.version_button.setEnabled(bool(item and item.data(0,ROLE)))

    def edit_version(self):
        item=self.existing.currentItem()
        if item is None or not item.data(0,ROLE):return
        path=Path(item.data(0,ROLE))
        try:
            group=version_group(self.project,path)
            selected=next(s for s,p in group if p==path)
            known={s.version.casefold():s.version for s,_ in group if s.version}
            initial=selected.version or (next(iter(known.values())) if len(known)==1 else "")
            value,ok=QInputDialog.getText(self,tr("Update version (optional)"),
                tr("Enter the known version for {name}. Leave blank if unknown. This changes only software information for {count} folder(s) in this team.",name=selected.template.software,count=len(group)),
                QLineEdit.EchoMode.Normal,initial)
            if not ok:return
            update_environment_version(self.project,path,value,expected=group)
            self.refresh_existing();self.update_preview()
            QMessageBox.information(self,"eMS",tr("Version information saved. Project folders and native files are unchanged."))
        except (OSError,ValueError) as exc:
            self.refresh_existing();self.update_preview();QMessageBox.warning(self,"eMS",tr(str(exc)))

    def open_existing(self,item,*_):
        value=item.data(0,ROLE)
        if not value:return
        p=Path(value)
        if not p.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))):
            QMessageBox.warning(self,"eMS",tr("Windows could not open this path."))

    def apply(self):
        try:
            choices=self.selection()
            if self.project is None:self.entries=choices;self.accept();return
            add_environments(self.project,choices)
            self.entries=[];self.templates=load_library();self.populate();self.refresh_existing()
            QMessageBox.information(self,"eMS",tr("Software folders created. Existing project files are unchanged."))
        except (OSError,ValueError) as exc:
            self.refresh_existing();self.update_preview();QMessageBox.warning(self,"eMS",tr(str(exc)))

