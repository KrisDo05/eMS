"""Dashboard and optional project tracking editor."""
from datetime import date
from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,QPushButton,
    QLabel,QProgressBar,QDialog,QFormLayout,QComboBox,QDateEdit,QCheckBox,QMessageBox,
    QScrollArea,QSizePolicy,QTabWidget)
from i18n import tr
from tracking_core import STAGES,STATUSES,DUE_WINDOW,Tracking,read_tracking,save_tracking,dashboard_summary
from theme import ACCENT,SUCCESS,WARNING,DANGER,MUTED
from analytics_ui import ProjectAnalytics,Plot


def text(value="",name="",wrap=False):
    label=QLabel(tr(value));label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(wrap)
    if name:label.setObjectName(name)
    return label


def action(value,callback,primary=False):
    b=QPushButton(tr(value));b.clicked.connect(callback)
    if primary:b.setObjectName("primary")
    return b


def card():
    shell=QFrame();shell.setObjectName("card")
    layout=QVBoxLayout(shell);layout.setContentsMargins(18,16,18,16);layout.setSpacing(8)
    return shell,layout


class PortfolioDashboard(QWidget):
    def __init__(self,create,refresh,projects,open_project):
        super().__init__();self.open_project=open_project
        layout=QVBoxLayout(self);layout.setContentsMargins(24,22,24,18);layout.setSpacing(16)
        header=QHBoxLayout();heading=QVBoxLayout();heading.setSpacing(3)
        heading.addWidget(text("Overview","title"))
        heading.addWidget(text("Engineering project portfolio","muted"))
        header.addLayout(heading,1);header.addWidget(action("Refresh",refresh))
        header.addWidget(action("+ Create project",create,True));layout.addLayout(header)
        filters=QHBoxLayout();filters.addWidget(text("Customer"))
        self.customer_filter=QComboBox();self.customer_filter.addItem(tr("All customers"),None);filters.addWidget(self.customer_filter,1)
        filters.addStretch(1);layout.addLayout(filters)
        self._rows=[];self._storage=None;self._warnings=()
        self.customer_filter.currentIndexChanged.connect(self.render_filtered)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(scroll,1);body=QWidget();scroll.setWidget(body)
        body_layout=QVBoxLayout(body);body_layout.setContentsMargins(0,0,4,0);body_layout.setSpacing(16)
        self.metric_grid=QGridLayout();self.metric_grid.setSpacing(12);body_layout.addLayout(self.metric_grid)
        self.metrics={};self.metric_cards=[]
        for key,title,note,color in (
            ("total","Total projects","Filtered portfolio",ACCENT),
            ("active","In progress","Status confirmed",SUCCESS),
            ("due","Due soon","Next 14 days",WARNING),
            ("handover","Waiting handover","Status confirmed",ACCENT),
            ("overdue","Overdue","Past due date",DANGER),
        ):
            shell,box=card();shell.setMinimumHeight(120)
            box.addWidget(text(title,"metricLabel",True))
            value=text("0","metricValue");value.setStyleSheet("color:"+color+";");box.addWidget(value)
            box.addWidget(text(note,"metricNote",True))
            self.metrics[key]=value;self.metric_cards.append(shell)
        self.columns=0;self.arrange_metrics(5)
        middle=QGridLayout();middle.setSpacing(14);body_layout.addLayout(middle)
        pipeline,p=card();p.addWidget(text("Open projects by stage","section"));p.setSpacing(18)
        self.bars={};self.stage_counts={}
        for stage in STAGES:
            row=QHBoxLayout();row.setSpacing(8)
            caption=text(stage);caption.setMinimumWidth(95);row.addWidget(caption)
            bar=QProgressBar();bar.setTextVisible(False);bar.setRange(0,1);bar.setValue(0);row.addWidget(bar,1)
            counter=text("0");counter.setAlignment(Qt.AlignmentFlag.AlignRight);counter.setMinimumWidth(25);row.addWidget(counter)
            p.addLayout(row);self.bars[stage]=bar;self.stage_counts[stage]=counter
        p.addStretch();middle.addWidget(pipeline,0,0)
        deadlines,d=card();d.addWidget(text("Upcoming deadlines","section"))
        self.deadline_body=QWidget();self.deadline_body.setObjectName("cardBody")
        self.deadline_rows=QVBoxLayout(self.deadline_body);self.deadline_rows.setContentsMargins(0,0,0,0);self.deadline_rows.setSpacing(9)
        d.addWidget(self.deadline_body,1);middle.addWidget(deadlines,0,1);middle.setColumnStretch(0,5);middle.setColumnStretch(1,4)
        self.middle=middle;self.pipeline=pipeline;self.deadlines=deadlines;self.stacked_middle=False
        overview,o=card()
        title=QHBoxLayout();title.addWidget(text("Project tracking","section"),1)
        title.addWidget(action("View projects",projects));o.addLayout(title)
        self.coverage=text("","muted",True);o.addWidget(self.coverage)
        self.storage_note=text("","muted",True);o.addWidget(self.storage_note)
        body_layout.addWidget(overview)
        distribution,dl=card();dl.addWidget(text("Portfolio by status","section"))
        self.status_plot=Plot("portfolio",175);dl.addWidget(self.status_plot)
        body_layout.addWidget(distribution);body_layout.addStretch()

    def arrange_metrics(self,columns):
        if columns==self.columns:return
        self.columns=columns
        for i,shell in enumerate(self.metric_cards):
            self.metric_grid.removeWidget(shell);self.metric_grid.addWidget(shell,i//columns,i%columns)
        for i in range(5):self.metric_grid.setColumnStretch(i,1 if i<columns else 0)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"metric_cards"):
            self.arrange_metrics(5 if self.width()>=940 else 3 if self.width()>=600 else 2)
        if hasattr(self,"middle"):
            stack=self.width()<850
            if stack!=self.stacked_middle:
                self.stacked_middle=stack
                self.middle.removeWidget(self.deadlines)
                self.middle.addWidget(self.deadlines,1 if stack else 0,0 if stack else 1)
                self.middle.setColumnStretch(1,0 if stack else 4)

    def refresh(self,rows,storage,warnings=()):
        self._rows=list(rows);self._storage=storage;self._warnings=warnings
        selected=self.customer_filter.currentData();self.customer_filter.blockSignals(True);self.customer_filter.clear()
        self.customer_filter.addItem(tr("All customers"),None)
        customers=sorted({str(data.get("Customer Name","")).strip() for _,data,_ in rows if str(data.get("Customer Name","")).strip()},key=str.casefold)
        for customer in customers:self.customer_filter.addItem(customer,customer)
        index=self.customer_filter.findData(selected)
        self.customer_filter.setCurrentIndex(max(0,index));self.customer_filter.blockSignals(False)
        self.render_filtered()
    def render_filtered(self,*_):
        customer=self.customer_filter.currentData()
        rows=[r for r in self._rows if customer is None or str(r[1].get("Customer Name","")).strip()==customer]
        storage=self._storage;warnings=self._warnings
        counts,stages,deadlines=dashboard_summary(rows)
        self.status_plot.assign([(status,sum(r[2].status==status for r in rows),0) for status in STATUSES]+[("Not configured",sum(not r[2].status for r in rows),0)] if rows else [])
        for key,value in self.metrics.items():value.setText(str(counts[key]))
        maximum=max(1,sum(stages.values()))
        for stage,count in stages.items():
            self.bars[stage].setRange(0,maximum);self.bars[stage].setValue(count)
            self.stage_counts[stage].setText(str(count))
        while self.deadline_rows.count():
            item=self.deadline_rows.takeAt(0)
            if item.widget():item.widget().deleteLater()
        if not deadlines:
            self.deadline_rows.addWidget(text("No confirmed deadlines. Set project tracking to show dates here.","muted",True))
        for due,path,data,tracking in deadlines[:4]:
            shell=QFrame();shell.setStyleSheet("QFrame {background:#F8F7F5;border:1px solid #D5D1CC;border-radius:8px;} QLabel {border:0;background:transparent;}")
            box=QVBoxLayout(shell);box.setContentsMargins(11,6,11,8);box.setSpacing(3)
            full=str(data.get("Project Code",""))+"  ·  "+str(data.get("Project Name",""))
            name=full if len(full)<=46 else full[:43]+"…"
            b=action(name,lambda checked=False,p=path:self.open_project(p))
            b.setObjectName("quiet");b.setToolTip(full);b.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);box.addWidget(b)
            status=text((tr(tracking.stage) if tracking.stage else tr(tracking.status))+"  ·  "+tr("Due {date}",date=due.strftime("%d/%m/%Y")))
            if due<date.today():status.setStyleSheet("color:"+DANGER+";")
            elif (due-date.today()).days<=DUE_WINDOW:status.setStyleSheet("color:"+WARNING+";")
            else:status.setStyleSheet("color:"+MUTED+";")
            box.addWidget(status);self.deadline_rows.addWidget(shell)
        self.deadline_rows.addStretch()
        self.coverage.setText(tr("{tracked}/{total} projects have a confirmed status. {missing} open projects have no due date.",tracked=counts["total"]-counts["untracked"],total=counts["total"],missing=counts["without_due"]))
        self.storage_note.setText(tr("Storage: {path}",path=str(storage or tr("Not configured")))+("  |  "+"; ".join(warnings) if warnings else ""))


class Dashboard(QWidget):
    """Portfolio and project drill-down; retain old metrics API and navigation."""
    def __init__(self,create,refresh,projects,open_project):
        super().__init__();layout=QVBoxLayout(self);layout.setContentsMargins(12,10,12,10);layout.setSpacing(8)
        self.views=QTabWidget();self.portfolio=PortfolioDashboard(create,refresh,projects,open_project)
        self.analytics=ProjectAnalytics(refresh,open_project);self.metrics=self.portfolio.metrics
        self.views.addTab(self.portfolio,tr("Portfolio Dashboard"));self.views.addTab(self.analytics,tr("Project Intelligence"));layout.addWidget(self.views,1)
    def refresh(self,rows,storage,warnings=()):
        self.portfolio.refresh(rows,storage,warnings);self.analytics.set_projects(rows)
    def open_project_dashboard(self,path):
        self.analytics.select(path);self.views.setCurrentIndex(1)


class TrackingDialog(QDialog):
    def __init__(self,parent,path,data):
        super().__init__(parent);self.path=path;self.tracking,self.revision=read_tracking(path)
        self.setWindowTitle(tr("Project tracking"));self.resize(480,355)
        layout=QVBoxLayout(self);layout.setContentsMargins(24,20,24,20);layout.setSpacing(14)
        layout.addWidget(text(str(data.get("Project Code","")),"title"))
        layout.addWidget(text(str(data.get("Project Name","")),"muted",True))
        form=QFormLayout();form.setSpacing(12)
        self.stage=QComboBox();self.status=QComboBox()
        for combo,values,current in ((self.stage,STAGES,self.tracking.stage),(self.status,STATUSES,self.tracking.status)):
            combo.addItem(tr("Not configured"),"")
            for value in values:combo.addItem(tr(value),value)
            combo.setCurrentIndex(combo.findData(current))
        form.addRow(tr("Stage"),self.stage);form.addRow(tr("Project status"),self.status)
        row=QHBoxLayout();self.has_due=QCheckBox(tr("Set due date"));row.addWidget(self.has_due)
        self.due=QDateEdit();self.due.setCalendarPopup(True);self.due.setDisplayFormat("dd/MM/yyyy")
        self.due.setDate(QDate.fromString(self.tracking.due,"yyyy-MM-dd") if self.tracking.due else QDate.currentDate())
        self.has_due.setChecked(bool(self.tracking.due));self.due.setEnabled(self.has_due.isChecked())
        self.has_due.toggled.connect(self.due.setEnabled);row.addWidget(self.due,1);form.addRow(tr("Deadline"),row)
        layout.addLayout(form)
        layout.addWidget(text("Tracking is stored separately from the original project information and folder structure.","muted",True))
        layout.addStretch();buttons=QHBoxLayout();buttons.addStretch()
        buttons.addWidget(action("Cancel",self.reject));buttons.addWidget(action("Save tracking",self.save,True));layout.addLayout(buttons)

    def save(self):
        due=self.due.date().toString("yyyy-MM-dd") if self.has_due.isChecked() else ""
        try:save_tracking(self.path,Tracking(self.stage.currentData(),self.status.currentData(),due),self.revision);self.accept()
        except (OSError,ValueError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

