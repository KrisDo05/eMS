"""Integrated release inbox. Release text is always rendered as inert plain text."""
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QScrollArea,QSizePolicy,QProgressBar)
from i18n import tr,language
from notification_core import note_lines,RELEASES_URL

STYLE="""
QWidget#releasePage {background:#F1F3F5;}
QWidget#releaseCanvas {background:#F1F3F5;}
QFrame#releaseCard {background:white;border:1px solid #DFE3E7;border-radius:11px;}
QFrame#releaseSummary {background:#FFFFFF;border:1px solid #DFE3E7;border-radius:11px;}
QLabel#releaseKicker {color:#A94B0C;font-size:12px;font-weight:750;}
QLabel#releaseVersion {color:#26313B;font-size:27px;font-weight:750;}
QLabel#releaseHeading {color:#26313B;font-size:19px;font-weight:750;}
QLabel#releaseSection {color:#29353F;font-size:16px;font-weight:750;}
QLabel#releaseText {color:#3E4A54;font-size:14px;}
QLabel#releaseMuted {color:#667581;font-size:12px;}
QLabel#releaseBullet {background:#FFF0E2;border:1px solid #F5D4B6;border-radius:7px;color:#A4480A;font-size:12px;font-weight:700;}
QLabel#versionChip {background:#F3F5F7;border:1px solid #DFE3E7;border-radius:7px;padding:6px 10px;color:#45525D;font-weight:650;}
QLabel#newVersionChip {background:#FFF1E5;color:#A74C11;border:1px solid #F1CDA9;border-radius:7px;padding:6px 10px;font-weight:750;}
QFrame#releaseDivider {background:#E4E8EB;border:0;min-height:1px;max-height:1px;}
QFrame#releaseCallout {background:#F2F6F8;border:1px solid #DEE6EB;border-radius:7px;}
QFrame#releaseCard QLabel,QFrame#releaseSummary QLabel {background:transparent;}
QFrame#releaseSummary QLabel#versionChip {background:#F3F5F7;}
QFrame#releaseSummary QLabel#newVersionChip {background:#FFF1E5;}
QLabel#releaseError {color:#A52B37;font-size:13px;}
QPushButton#releasePrimary {background:#E67E22;color:#242C33;font-weight:750;border:1px solid #D56C17;border-radius:7px;padding:11px 14px;}
QPushButton#releasePrimary:hover {background:#F19342;}
QPushButton#releasePrimary:disabled {background:#E9ECEF;color:#9BA2A8;border-color:#DDE2E6;}
QPushButton#releaseSecondary {background:#FFFFFF;color:#3A4650;border:1px solid #D5DBE0;border-radius:7px;padding:9px 13px;}
QPushButton#releaseSecondary:hover {background:#FAF0E7;border-color:#D7A87F;}
QPushButton#releaseSecondary:disabled {background:#F4F5F6;color:#979EA5;border-color:#E1E5E8;}
"""

def label(text="",name=None,wrap=True):
    x=QLabel(text);x.setTextFormat(Qt.TextFormat.PlainText);x.setWordWrap(wrap)
    if name:x.setObjectName(name)
    x.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Preferred);return x

def button(title,fn,primary=False):
    b=QPushButton(tr(title));b.setObjectName("releasePrimary" if primary else "releaseSecondary")
    b.clicked.connect(fn);b.setCursor(Qt.CursorShape.PointingHandCursor);return b

def card(name="releaseCard"):
    c=QFrame();c.setObjectName(name);l=QVBoxLayout(c);l.setContentsMargins(22,19,22,19);l.setSpacing(11);return c,l

def divider():
    d=QFrame();d.setObjectName("releaseDivider");d.setFixedHeight(1);return d

def size_text(size):
    return f"{size/1024/1024:.1f} MiB" if size else "—"

class NotificationPage(QWidget):
    def __init__(self,controller,parent=None):
        super().__init__(parent);self.controller=controller;self.setObjectName("releasePage");self.setStyleSheet(STYLE)
        root=QVBoxLayout(self);root.setContentsMargins(24,22,24,18);root.setSpacing(13)
        header=QHBoxLayout();title=QVBoxLayout();title.setSpacing(4)
        title.addWidget(label(tr("Notifications"),"title"))
        title.addWidget(label(tr("Release notes and software updates. You choose when to install."),"releaseMuted"))
        header.addLayout(title,1)
        self.check_button=button("Check for updates",controller.request_check);header.addWidget(self.check_button,0,Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);root.addWidget(self.scroll,1)
        self.render()

    def render(self):
        c=self.controller;notice=c.notice;current="v"+c.current.lstrip("v");new=c.newer;mode=c.policy.mode(notice.tag) if new else ""
        self.check_button.setEnabled(not c.busy and c.receipt is None and not c.installing and c.phase not in ("checking","downloading"))
        self.check_button.setText(tr("Checking…") if c.phase=="checking" else tr("Check for updates"))
        old=self.scroll.takeWidget()
        if old:old.deleteLater()
        canvas=QWidget();canvas.setObjectName("releaseCanvas");content=QVBoxLayout(canvas);content.setContentsMargins(0,0,4,8);content.setSpacing(14)
        summary,sl=card("releaseSummary")
        kicker=tr("UPDATE AVAILABLE") if new else tr("SOFTWARE UPDATE")
        sl.addWidget(label(kicker,"releaseKicker"))
        heading=tr("A new eMS release is ready") if new else (tr("You are up to date") if notice else tr("Check for a stable release"))
        if c.phase=="checking":heading=tr("Checking for updates…")
        if c.phase=="error":heading=tr("Could not complete update check") if not notice else tr("Update information")
        sl.addWidget(label(heading,"releaseVersion"))
        versions=QHBoxLayout();versions.setSpacing(8)
        for title,value,name in (("Installed version",current,"versionChip"),("Latest stable release",notice.tag if notice else "—","newVersionChip" if new else "versionChip"),("Released",notice.published if notice and notice.published else "—","versionChip"),("Download size",size_text(notice.sizes.get(c.package)) if notice else "—","versionChip")):
            box=QVBoxLayout();box.setSpacing(5);box.addWidget(label(tr(title),"releaseMuted"));box.addWidget(label(value,name));versions.addLayout(box,1)
        sl.addLayout(versions)
        content.addWidget(summary)
        columns=QHBoxLayout();columns.setSpacing(14);content.addLayout(columns)
        notes,nl=card();nl.addWidget(label(tr("What's new"),"releaseHeading"))
        if notice:
            nl.addWidget(label(tr("Release notes for {tag}",tag=notice.tag),"releaseMuted"))
            for kind,text in note_lines(notice.body,language()):
                if kind=="heading":
                    nl.addSpacing(4);nl.addWidget(label(text,"releaseSection"))
                elif kind=="bullet":
                    r=QHBoxLayout();r.setSpacing(10)
                    mark=label("•","releaseBullet",False);mark.setAlignment(Qt.AlignmentFlag.AlignCenter);mark.setFixedSize(22,22);r.addWidget(mark,0,Qt.AlignmentFlag.AlignTop)
                    value=label(text,"releaseText");value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);r.addWidget(value,1);nl.addLayout(r)
                else:
                    value=label(text,"releaseText");value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);nl.addWidget(value)
            if not notice.body.strip():nl.addWidget(label(tr("No release notes were supplied for this version."),"releaseMuted"))
        else:nl.addWidget(label(tr("Release notes will appear here after an online check."),"releaseText"))
        nl.addStretch()
        columns.addWidget(notes,68)
        decision,dl=card();decision.setMinimumWidth(270);decision.setMaximumWidth(365)
        dl.addWidget(label(tr("Update options"),"releaseHeading"))
        self.action_button=None;self.later_button=None;self.skip_button=None
        if c.phase=="checking":
            dl.addWidget(label(tr("Checking the stable release channel…"),"releaseText"))
        elif c.phase=="downloading":
            dl.addWidget(label(tr("Downloading and verifying SHA-256. Do not close eMS until this finishes."),"releaseText"))
        elif c.receipt is not None:
            dl.addWidget(label(tr("Download verified. Restart only when you are ready."),"releaseText"))
            self.action_button=button("Install and restart",c.request_install,True);self.action_button.setEnabled(not c.busy);dl.addWidget(self.action_button)
            dl.addWidget(button("Discard downloaded update",lambda:c.discard_download()))
        elif new:
            dl.addWidget(label(tr("This update is optional. Your current version will continue to work."),"releaseText"))
            action="Download update" if c.mode=="exe" else ("Download portable ZIP" if c.mode=="portable" else "Open release")
            self.action_button=button(action,c.request_download,True);self.action_button.setEnabled(c.available);dl.addWidget(self.action_button)
            self.later_button=button("Remind me tomorrow",c.remind_later);self.skip_button=button("Skip this version",c.skip_release)
            for b in (self.later_button,self.skip_button):b.setEnabled(not c.busy);dl.addWidget(b)
            if mode=="skipped":dl.addWidget(label(tr("This version is muted. A newer version will notify you again."),"releaseMuted"))
            elif mode=="snoozed":dl.addWidget(label(tr("Reminder paused for 24 hours."),"releaseMuted"))
            if not notice.package_ready(c.package):dl.addWidget(label(tr("The required package or checksum is not published yet."),"releaseError"))
        elif c.phase=="error":dl.addWidget(label(tr("Could not confirm whether a newer release is available."),"releaseText"))
        elif c.phase=="idle":dl.addWidget(label(tr("Check for updates to see the latest release."),"releaseText"))
        else:dl.addWidget(label(tr("There is no newer stable release to install."),"releaseText"))
        if c.phase in ("checking","downloading"):
            progress=QProgressBar();progress.setRange(0,0);progress.setTextVisible(False);dl.addWidget(progress)
        if c.error:
            dl.addWidget(label(tr("Check or download failed. Try again."),"releaseError"));dl.addWidget(label(c.error,"releaseMuted"))
        if c.pref_error:dl.addWidget(label(tr("Notification preference could not be saved."),"releaseError"))
        dl.addWidget(divider());dl.addWidget(label(tr("Before installing"),"releaseSection"))
        dl.addWidget(label(tr("Review the release notes and save any open work. The EXE is verified and the previous executable is kept as a backup."),"releaseMuted"))
        if c.mode!="exe":dl.addWidget(label(tr("Portable ZIP and source editions are updated manually from GitHub Releases."),"releaseMuted"))
        dl.addStretch()
        dl.addWidget(button("Release history",lambda:QDesktopServices.openUrl(QUrl(RELEASES_URL))))
        if notice:dl.addWidget(button("View on GitHub",c.open_release))
        columns.addWidget(decision,32)
        content.addStretch(1);self.scroll.setWidget(canvas)
