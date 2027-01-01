"""Native Qt analytics workspace. All charts use project-local recorded data."""
from datetime import date,timedelta
from pathlib import Path
from PySide6.QtCore import Qt,QDate,QRectF,QPointF
from PySide6.QtGui import QColor,QPainter,QPen,QFont,QPainterPath,QFontMetrics
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,
    QTableWidget,QTableWidgetItem,QHeaderView,QComboBox,QDateEdit,QSpinBox,QMessageBox,
    QScrollArea,QTabWidget,QAbstractItemView,QLineEdit,QSizePolicy)
from analytics_core import (Task,Schedule,PHASES,SITE_PHASES,new_task,read_schedule,save_schedule,record_progress,
    progress_summary,curves,site_matrix,punch_summary,day)
from i18n import tr
from theme import BRAND
import uuid

INK="#263545";SUB="#607388";GRID="#E4EAF0";ORANGE="#E67E22";BLUE="#7089A5";GREEN="#278960";RED="#B6383B"
LEFT=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft
CENTER=Qt.AlignmentFlag.AlignCenter
RIGHT=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight
def label(txt="",name="",wrap=False):
    x=QLabel(txt);x.setTextFormat(Qt.TextFormat.PlainText);x.setWordWrap(wrap)
    if name:x.setObjectName(name)
    return x
def btn(title,fn,primary=False):
    b=QPushButton(tr(title));b.clicked.connect(fn)
    if primary:b.setObjectName("primary")
    return b
def card(title,subtitle=""):
    c=QFrame();c.setObjectName("card");layout=QVBoxLayout(c);layout.setContentsMargins(16,14,16,14);layout.setSpacing(8)
    layout.addWidget(label(tr(title),"section",True))
    if subtitle:layout.addWidget(label(tr(subtitle),"muted",True))
    return c,layout
def item(text):
    i=QTableWidgetItem(str(text));i.setFlags(i.flags() & ~Qt.ItemFlag.ItemIsEditable);return i
def table(headers):
    t=QTableWidget(0,len(headers));t.setHorizontalHeaderLabels([tr(x) for x in headers]);t.verticalHeader().hide()
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setAlternatingRowColors(True);t.setShowGrid(False);t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.verticalHeader().setDefaultSectionSize(31);return t
def fill_table(t,rows):
    t.setRowCount(len(rows))
    for i,row in enumerate(rows):
        for j,v in enumerate(row):t.setItem(i,j,item(v))
def pct(v):return "—" if v is None else f"{v:.1f}%"
def qdate(value):
    x=QDateEdit(QDate.fromString(value,"yyyy-MM-dd"));x.setDisplayFormat("yyyy-MM-dd");x.setCalendarPopup(True)
    x.setMinimumDate(QDate(2000,1,1));x.setMaximumDate(QDate(2100,12,31));return x

class ScheduleDialog(QDialog):
    """Plan editor: existing baseline locks once any observed progress is recorded."""
    def __init__(self,parent,path,code):
        super().__init__(parent);self.path=path;self.data,self.rev=read_schedule(path)
        self.setWindowTitle(tr("Master Schedule")+" | "+code);self.resize(1130,580)
        main=QVBoxLayout(self);main.setContentsMargins(22,18,22,18);main.setSpacing(11)
        main.addWidget(label(tr("Master Schedule"),"title"))
        main.addWidget(label(tr("Define the plan, responsible owner and relative weight for each task. The baseline locks after the first progress snapshot."),"muted",True))
        self.grid=QTableWidget(0,7);self.grid.setHorizontalHeaderLabels([tr(x) for x in ("Task","Phase","Area / station","Owner","Planned Start","Planned Finish","Weight")])
        self.grid.verticalHeader().hide();self.grid.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.grid.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection);self.grid.setAlternatingRowColors(True)
        for col,width in enumerate((250,145,135,125,130,130,75)):self.grid.setColumnWidth(col,width)
        self.grid.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.grid.verticalHeader().setDefaultSectionSize(39);main.addWidget(self.grid,1)
        self.ids=[]
        for task in self.data.tasks:self.add(task=task)
        locked=bool(self.data.history)
        if locked:
            self.grid.setEnabled(False)
            main.addWidget(label(tr("Baseline locked. Historical progress uses the original task weights and dates."),"statusPill",True))
        else:
            row=QHBoxLayout();row.addWidget(btn("+ Add task",lambda:self.add()));row.addWidget(btn("Remove selected task",self.remove));row.addStretch();main.addLayout(row)
        foot=QHBoxLayout();foot.addStretch();foot.addWidget(btn("Close" if locked else "Cancel",self.reject))
        if not locked:foot.addWidget(btn("Save baseline",self.save,True))
        main.addLayout(foot)
    def add(self,task=None):
        if len(self.ids)>=500:return
        i=self.grid.rowCount();self.grid.insertRow(i);self.ids.append(task.id if task else uuid.uuid4().hex)
        start=task.start if task else date.today().isoformat();finish=task.finish if task else date.today().isoformat()
        name=QLineEdit(task.name if task else "");phase=QComboBox()
        for ph in PHASES:phase.addItem(tr(ph),ph)
        if task:phase.setCurrentIndex(phase.findData(task.phase))
        area=QLineEdit(task.area if task else "");owner=QLineEdit(task.owner if task else "")
        weight=QSpinBox();weight.setRange(1,1000);weight.setValue(task.weight if task else 1)
        for j,w in enumerate((name,phase,area,owner,qdate(start),qdate(finish),weight)):self.grid.setCellWidget(i,j,w)
    def remove(self):
        i=self.grid.currentRow()
        if i>=0:self.ids.pop(i);self.grid.removeRow(i)
    def save(self):
        try:
            tasks=[]
            for i,ident in enumerate(self.ids):
                w=[self.grid.cellWidget(i,j) for j in range(7)]
                tasks.append(Task(ident,w[0].text().strip(),w[1].currentData(),w[2].text().strip(),w[3].text().strip(),w[4].date().toString("yyyy-MM-dd"),w[5].date().toString("yyyy-MM-dd"),w[6].value()).validate())
            if not tasks:raise ValueError("Add at least one task before saving.")
            save_schedule(self.path,Schedule(tuple(tasks),self.data.history),self.rev);self.accept()
        except (ValueError,OSError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

class ProgressDialog(QDialog):
    def __init__(self,parent,path,code):
        super().__init__(parent);self.path=path;self.data,self.rev=read_schedule(path);self.setWindowTitle(tr("Record progress")+" | "+code);self.resize(780,590)
        main=QVBoxLayout(self);main.setContentsMargins(22,18,22,18);main.setSpacing(12)
        main.addWidget(label(tr("Record progress"),"title"))
        main.addWidget(label(tr("Record the observed completion of every task. Saving locks the baseline; previous dates stay unchanged."),"muted",True))
        row=QHBoxLayout();row.addWidget(label(tr("Progress date")));self.when=qdate(date.today().isoformat());self.when.setMaximumDate(QDate.currentDate())
        if self.data.history:self.when.setMinimumDate(QDate.fromString(self.data.history[-1].date,"yyyy-MM-dd"))
        row.addWidget(self.when);row.addStretch();main.addLayout(row)
        self.grid=table(("Task","Phase","Area / station","Actual progress"));self.grid.setRowCount(len(self.data.tasks));self.grid.verticalHeader().setDefaultSectionSize(38)
        self.grid.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.grid.setColumnWidth(3,140)
        self.spins={}
        latest=self.data.history[-1].progress if self.data.history else {}
        for i,t in enumerate(self.data.tasks):
            for j,v in enumerate((t.name,tr(t.phase),t.area or "—")):self.grid.setItem(i,j,item(v))
            spin=QSpinBox();spin.setRange(0,100);spin.setSuffix("%");spin.setValue(latest.get(t.id,0));self.grid.setCellWidget(i,3,spin);self.spins[t.id]=spin
        main.addWidget(self.grid,1)
        foot=QHBoxLayout();foot.addStretch();foot.addWidget(btn("Cancel",self.reject));save=btn("Save progress",self.save,True);save.setEnabled(bool(self.data.tasks));foot.addWidget(save);main.addLayout(foot)
    def save(self):
        try:
            when=self.when.date().toString("yyyy-MM-dd")
            if self.data.history and self.data.history[-1].date==when:
                if QMessageBox.question(self,"eMS",tr("Replace the progress snapshot for this same date?"))!=QMessageBox.StandardButton.Yes:return
            result=record_progress(self.data,when,{k:v.value() for k,v in self.spins.items()})
            save_schedule(self.path,result,self.rev);self.accept()
        except (ValueError,OSError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))

class Plot(QWidget):
    """Small precise native painter charts; no web engine or optional chart dependency."""
    def __init__(self,kind,height=210):
        super().__init__();self.kind=kind;self.data=None;self.setMinimumHeight(height);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Minimum)
        self.setAccessibleName(kind);self.setStyleSheet("background:#FFFFFF;")
    def assign(self,data):
        self.data=data
        if self.kind in ("phases","punch","portfolio","gantt"):
            n=len(data or []) if self.kind!="gantt" else len(data.tasks) if data else 0
            self.setMinimumHeight(max(145,min(n,15)*23+52))
        self.update()
    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(475,self.minimumHeight())
    def txt(self,p,rect,value,color=SUB,align=LEFT,bold=False):
        p.setPen(QColor(color));font=QFont(self.font());font.setPixelSize(12);font.setBold(bold);p.setFont(font)
        value=QFontMetrics(font).elidedText(str(value),Qt.TextElideMode.ElideRight,max(0,int(rect.width())))
        p.drawText(rect,align,value)
    def line(self,p,a,b,color,width=1,dash=False):
        pen=QPen(QColor(color),width)
        if dash:pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen);p.drawLine(a,b)
    def rect(self,p,x,y,w,h,color,r=3):
        if w<=0 or h<=0:return
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(color));p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    def empty(self,p):
        self.txt(p,QRectF(8,0,self.width()-16,self.height()),tr("No recorded data"),SUB,CENTER)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.data:return self.empty(p)
        if self.kind=="curve":self.curve(p)
        elif self.kind=="phases":self.bars(p,False)
        elif self.kind in ("punch","portfolio"):self.bars(p,True)
        elif self.kind=="gantt":self.gantt(p)
    def curve(self,p):
        plan,actual=self.data
        if not plan:return self.empty(p)
        w,h=self.width(),self.height();l=43;r=w-18;t=18;b=h-37
        start=min([d for d,v in plan+actual]);end=max([d for d,v in plan+actual]);span=max(1,(end-start).days)
        X=lambda d:l+(r-l)*(d-start).days/span
        Y=lambda value:b-(b-t)*value/100
        for v in (0,25,50,75,100):
            y=Y(v);self.line(p,QPointF(l,y),QPointF(r,y),GRID);self.txt(p,QRectF(0,y-9,l-6,18),str(v)+"%",SUB,RIGHT)
        count=3 if w<380 else 5
        ticks=sorted({start+timedelta(days=round(i*span/count)) for i in range(count+1)})
        for d in ticks:
            x=X(d);self.txt(p,QRectF(max(0,min(w-64,x-32)),b+7,64,22),d.strftime("%d/%m"),SUB,CENTER)
        def draw(rows,color,dash=False):
            if not rows:return
            pen=QPen(QColor(color),2.6)
            if dash:pen.setStyle(Qt.PenStyle.DashLine)
            path=QPainterPath(QPointF(X(rows[0][0]),Y(rows[0][1])))
            for d,v in rows[1:]:path.lineTo(QPointF(X(d),Y(v)))
            p.setPen(pen);p.setBrush(Qt.BrushStyle.NoBrush);p.drawPath(path)
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(color))
            if not dash:
                for d,v in rows[::max(1,len(rows)//50)]:p.drawEllipse(QPointF(X(d),Y(v)),3,3)
                d,v=rows[-1];p.drawEllipse(QPointF(X(d),Y(v)),4,4)
        if len(actual)>1:
            area=QPainterPath(QPointF(X(actual[0][0]),b))
            for d,v in actual:area.lineTo(QPointF(X(d),Y(v)))
            area.lineTo(QPointF(X(actual[-1][0]),b));area.closeSubpath()
            p.fillPath(area,QColor(230,126,34,28))
        draw(plan,BLUE,True);draw(actual,ORANGE)
    def bars(self,p,punch):
        rows=self.data[:15];w,h=self.width(),self.height();l=min(120,max(85,w*.29));r=w-47
        if r<=l:return
        maximum=max(1,max(x[1]+x[2] for x in rows)) if punch else 100
        step=min(26,max(18,(h-16)/max(1,len(rows))))
        for i,row in enumerate(rows):
            name,a,v=row;y=8+i*step
            self.txt(p,QRectF(2,y,l-8,step),tr(name),INK)
            self.rect(p,l,y+6,r-l,12,"#E9EEF2")
            if punch:
                done,opened=a,v;dw=(r-l)*done/maximum;ow=(r-l)*opened/maximum
                self.rect(p,l,y+6,dw,12,ORANGE if self.kind=="portfolio" else GREEN,2);self.rect(p,l+dw,y+6,ow,12,ORANGE,2);val=str(done+opened)
            else:
                target,actual=a,v
                if actual is not None:self.rect(p,l,y+6,(r-l)*actual/100,12,GREEN if actual==100 else ORANGE)
                x=l+(r-l)*target/100;self.line(p,QPointF(x,y+2),QPointF(x,y+22),BLUE,2);val=pct(actual)
            self.txt(p,QRectF(r+3,y,w-r-4,step),val,INK,RIGHT,True)
    def gantt(self,p):
        s=self.data
        if not s.tasks:return self.empty(p)
        tasks=sorted(s.tasks,key=lambda t:(t.start,t.name.casefold()))[:15]
        start=min(day(t.start) for t in s.tasks);end=max(day(t.finish) for t in s.tasks)
        span=(end-start).days+1;w=self.width();l=min(220,max(125,w*.28));r=w-17;plot=r-l
        if plot<=0:return
        X=lambda d:l+plot*(d-start).days/span
        latest=s.history[-1].progress if s.history else {}
        for i in range(5):
            d=start+timedelta(days=round(i*(span-1)/4))
            self.txt(p,QRectF(max(0,min(w-65,X(d)-32)),0,65,24),d.strftime("%d/%m/%y"),SUB,CENTER)
            self.line(p,QPointF(X(d),27),QPointF(X(d),self.height()-16),GRID)
        for i,t in enumerate(tasks):
            y=30+i*23;v=latest.get(t.id)
            self.txt(p,QRectF(0,y,l-8,21),t.name+(f"  ({v}%)" if v is not None else ""),INK)
            self.rect(p,X(day(t.start)),y+3,max(3,plot*((day(t.finish)-day(t.start)).days+1)/span),15,GREEN if v==100 else ORANGE,4)

class ProjectAnalytics(QWidget):
    def __init__(self,refresh,open_project):
        super().__init__();self.do_refresh=refresh;self.open_project=open_project;self.rows=[];self.current=None;self.schedule=Schedule()
        root=QVBoxLayout(self);root.setContentsMargins(12,14,12,12);root.setSpacing(12)
        top=QHBoxLayout();heading=QVBoxLayout();heading.setSpacing(3)
        heading.addWidget(label(tr("Project Control Center"),"title"));heading.addWidget(label(tr("Project Intelligence · recorded project data"),"muted"));top.addLayout(heading,1)
        root.addLayout(top);sel=QHBoxLayout();sel.addWidget(label(tr("Project"),"section"));self.choice=QComboBox();self.choice.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);sel.addWidget(self.choice,1)
        self.plan_btn=btn("Master Schedule",self.edit_plan);self.record_btn=btn("Record progress",self.update_progress,True)
        sel.addWidget(self.plan_btn);sel.addWidget(self.record_btn);root.addLayout(sel)
        self.info=label("","muted",True);root.addWidget(self.info)
        self.metrics={};k=QGridLayout();k.setSpacing(10)
        for i,(key,title,desc) in enumerate((("plan","Planned progress","Weighted baseline"),("actual","Actual progress","Latest recorded snapshot"),("gap","Progress variance","Actual minus plan"),("open","Open punch items","Site collaboration register"))):
            c,box=card(title);v=label("—","metricValue");box.addWidget(v);n=label(tr(desc),"metricNote",True);box.addWidget(n);self.metrics[key]=v;k.addWidget(c,0,i);k.setColumnStretch(i,1)
        root.addLayout(k)
        self.tabs=QTabWidget();root.addWidget(self.tabs,1)
        self.curve=Plot("curve",226);self.phase=Plot("phases");self.punch=Plot("punch");self.gantt=Plot("gantt")
        self.curve2=Plot("curve",260);self.phase2=Plot("phases");self.punch2=Plot("punch")
        self.status=label("","muted",True);self.punch_status=label("","muted",True);self.site_status=label("","muted",True)
        self.risk=table(("Task","Phase","Owner","Planned Finish","Actual progress"));self.risk.setMinimumHeight(170)
        self.matrix=table(("Area / station",*SITE_PHASES));self.matrix.setMinimumHeight(180)
        self.tasks=table(("Task","Phase","Area / station","Owner","Planned Start","Planned Finish","Weight","Actual progress"));self.tasks.setMinimumHeight(180)
        self.site_table=table(("Team","Closed","Open"));self.site_table.setMinimumHeight(160)
        self.overview_grid=self.make_tab("Overview");self.progress_grid=self.make_tab("Progress & schedule");self.site_grid=self.make_tab("Site & quality")
        c,l=card("Progress S-Curve","Weighted plan (blue dashed) and recorded actual (orange).");l.addWidget(self.curve);l.addWidget(self.status)
        self.overview_grid.addWidget(c,0,0)
        c,l=card("Progress by phase","Orange/green: actual. Blue marker: plan.");l.addWidget(self.phase);self.overview_grid.addWidget(c,0,1)
        c,l=card("Punch List analytics","Closed (green), open (orange), grouped by team.");l.addWidget(self.punch);l.addWidget(self.punch_status);self.overview_grid.addWidget(c,1,0)
        c,l=card("Deadline watch","Unfinished overdue and due within 14 days, as of the latest observation.");l.addWidget(self.risk);self.overview_grid.addWidget(c,1,1)
        c,l=card("Master Schedule","Planned duration. Green: recorded 100%. First 15 tasks by planned start.");l.addWidget(self.gantt);self.progress_grid.addWidget(c,0,0,1,2)
        c,l=card("Progress S-Curve","No actual curve is invented before the first observation.");l.addWidget(self.curve2);self.progress_grid.addWidget(c,1,0)
        c,l=card("Progress by phase","Actual vs plan on the selected observation date.");l.addWidget(self.phase2);self.progress_grid.addWidget(c,1,1)
        c,l=card("Task detail");l.addWidget(self.tasks);self.progress_grid.addWidget(c,2,0,1,2)
        c,l=card("Commissioning matrix","Weighted completion from recorded tasks; blank means no data, not a pass.");l.addWidget(self.matrix);l.addWidget(self.site_status);self.site_grid.addWidget(c,0,0,1,2)
        c,l=card("Punch List analytics","Closed (green) and open (orange).");l.addWidget(self.punch2);self.site_grid.addWidget(c,1,0)
        c,l=card("Punch List by team");l.addWidget(self.site_table);self.site_grid.addWidget(c,1,1)
        self.choice.currentIndexChanged.connect(self.load);self.load()
    def make_tab(self,name):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        w=QWidget();layout=QGridLayout(w);layout.setContentsMargins(7,8,7,10);layout.setSpacing(12);layout.setColumnStretch(0,1);layout.setColumnStretch(1,1);layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(w);self.tabs.addTab(scroll,tr(name));return layout
    def set_projects(self,rows,preferred=None):
        selected=preferred or self.choice.currentData()
        self.rows=rows;self.choice.blockSignals(True);self.choice.clear()
        self.choice.addItem(tr("Select a project first."),None)
        for path,data,tracking in rows:self.choice.addItem(str(data.get("Project Code",""))+"  ·  "+str(data.get("Project Name","")),str(path))
        index=self.choice.findData(str(selected)) if selected is not None else -1
        self.choice.setCurrentIndex(index if index>=0 else 0);self.choice.blockSignals(False);self.load()
    def select(self,path):
        i=self.choice.findData(str(path));self.choice.setCurrentIndex(i if i>=0 else 0);self.load()
    def load(self,*_):
        selected=self.choice.currentData();self.current=next((r for r in self.rows if str(r[0])==selected),None)
        self.schedule=Schedule();error="";punch=None;punch_error=""
        if self.current:
            try:self.schedule,_=read_schedule(self.current[0])
            except (ValueError,OSError) as exc:error=str(exc)
            try:punch=punch_summary(self.current[0])
            except (ValueError,OSError,KeyError,TypeError) as exc:punch_error=str(exc)
        s=self.schedule;summary=progress_summary(s);actual=summary["actual"];plan=summary["plan"];gap=summary["gap"]
        self.plan_btn.setEnabled(self.current is not None and not error);self.record_btn.setEnabled(bool(s.tasks) and not error)
        self.metrics["plan"].setText(pct(plan));self.metrics["actual"].setText(pct(actual));self.metrics["actual"].setStyleSheet("color:"+ORANGE)
        self.metrics["gap"].setText("—" if gap is None else f"{gap:+.1f} "+tr("pp"));self.metrics["gap"].setStyleSheet("color:"+(RED if gap is not None and gap<0 else GREEN if gap is not None else INK))
        self.metrics["open"].setText(str(punch[0]["open"]) if punch is not None else "—")
        if error:self.info.setText(tr("Schedule could not be loaded: {error}",error=error))
        elif not self.current:self.info.setText(tr("Select a project first."))
        elif s.history:self.info.setText(tr("Latest observation: {date} · {count} snapshots",date=s.history[-1].date,count=len(s.history)))
        elif s.tasks:self.info.setText(tr("Baseline configured; no actual progress recorded."))
        else:self.info.setText(tr("No Master Schedule yet. Create a baseline to enable project analytics."))
        self.status.setText(tr("Comparison date: {date}",date=summary["asof"].isoformat()) if s.tasks else tr("No recorded data"))
        curve=curves(s);self.curve.assign(curve if curve[0] else None);self.curve2.assign(curve if curve[0] else None)
        self.phase.assign(summary["phases"]);self.phase2.assign(summary["phases"]);self.gantt.assign(s if s.tasks else None)
        punch_rows=punch[1] if punch is not None else []
        self.punch.assign(punch_rows);self.punch2.assign(punch_rows)
        self.punch_status.setText(tr("Punch register could not be loaded: {error}",error=punch_error) if punch_error else tr("No existing Punch List register.") if punch is None else tr("{closed} closed / {total} recorded",closed=punch[0]["closed"],total=punch[0]["total"]))
        fill_table(self.site_table,[(tr(k),done,opened) for k,done,opened in punch_rows])
        values=s.history[-1].progress if s.history else {}
        risk=summary["overdue"]+summary["due"]
        fill_table(self.risk,[(t.name,tr(t.phase),t.owner or "—",t.finish,pct(values.get(t.id))) for t in risk])
        fill_table(self.tasks,[(t.name,tr(t.phase),t.area or "—",t.owner or "—",t.start,t.finish,t.weight,pct(values.get(t.id))) for t in s.tasks])
        _,rows=site_matrix(s);fill_table(self.matrix,[(name,*[pct(v) for v in vals]) for name,vals in rows])
        for i,(_,vals) in enumerate(rows):
            for j,v in enumerate(vals,1):
                if v is None:continue
                it=self.matrix.item(i,j);it.setBackground(QColor("#D2EDE1" if v>=80 else "#FAE6C7" if v>=50 else "#F7D8D5" if v>0 else "#E6EBF0"));it.setForeground(QColor(INK))
        self.site_status.setText(tr("Commissioning progress is not safety or SAT approval."))
    def edit_plan(self):
        if not self.current:return
        try:
            if ScheduleDialog(self,self.current[0],str(self.current[1].get("Project Code",""))).exec():self.do_refresh()
        except (ValueError,OSError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))
    def update_progress(self):
        if not self.current:return
        try:
            if ProgressDialog(self,self.current[0],str(self.current[1].get("Project Code",""))).exec():self.do_refresh()
        except (ValueError,OSError) as exc:QMessageBox.warning(self,"eMS",tr(str(exc)))
