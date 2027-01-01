"""Release notice metadata and local notification preferences (no GUI or network)."""
from dataclasses import dataclass
from datetime import datetime, timezone
import re
import time
from update_core import version,asset_url

RELEASES_URL="https://github.com/KrisDo05/eMS/releases"
NOTICE_KEY="update_notice"
SNOOZE_SECONDS=24*60*60
ASSETS=("eMS.exe","eMS.exe.sha256","eMS-portable.zip","eMS-portable.zip.sha256")

@dataclass(frozen=True)
class ReleaseNotice:
    tag: str
    published: str
    body: str
    sizes: dict
    assets: dict

    @property
    def url(self):return RELEASES_URL+"/tag/"+self.tag

    def package_ready(self, name):
        return name in self.assets and name+".sha256" in self.assets

def parse_release(release):
    if not isinstance(release,dict):raise ValueError("Invalid release response")
    if release.get("draft") or release.get("prerelease"):return None
    tag=release.get("tag_name");version(tag)
    # Only stable release assets from the explicitly configured repository.
    assets={};sizes={}
    items=release.get("assets",[])
    if not isinstance(items,list):items=[]
    for item in items:
        if not isinstance(item,dict) or item.get("name") not in ASSETS:continue
        name=item["name"]
        try:assets[name]=asset_url(item.get("browser_download_url"),name,tag)
        except ValueError:continue
        size=item.get("size")
        if type(size) is int and size>0:sizes[name]=size
    stamp=release.get("published_at")
    try:
        value=datetime.fromisoformat(stamp.replace("Z","+00:00"))
        if value.tzinfo is not None:value=value.astimezone()
        published=value.strftime("%d/%m/%Y")
    except (AttributeError,ValueError,OverflowError):published=""
    body=release.get("body")
    if not isinstance(body,str):body=""
    body=body[:32000]
    return ReleaseNotice(tag,published,body,sizes,assets)

def release_notes(body, lang):
    """Optional bilingual release delimiters. Legacy publisher notes are original text."""
    blocks=re.split(r'(?im)^\s*<!--\s*ems:(vi|en)\s*-->\s*$',body)
    by_language={blocks[i]:blocks[i+1].strip() for i in range(1,len(blocks)-1,2)}
    return by_language.get(lang) or by_language.get("en") or by_language.get("vi") or body.strip()

def note_lines(body,lang):
    """Parse the small supported Markdown subset into safe plain-text UI rows.
    All unrecognized text including HTML, URLs and image syntax is inert.
    """
    lines=[]
    for line in release_notes(body,lang).splitlines():
        text=line.strip()
        if not text or text.startswith("<!-- ems:"):continue
        match=re.match(r"^#{1,6}\s+(.+)",text)
        if match:kind="heading";text=match.group(1)
        elif re.match(r"^[-*+]\s+",text):kind="bullet";text=re.sub(r"^[-*+]\s+","",text)
        else:kind="text"
        # Remove ordinary formatting delimiters without rendering or interpreting HTML.
        text=text.replace("**","").replace("__","").replace("`","")
        lines.append((kind,text))
    return lines

@dataclass
class NoticePolicy:
    read: str=""
    snoozed: str=""
    until: float=0.0
    skipped: str=""

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict):return cls()
        def tag(name):
            val=data.get(name,"")
            try:version(val);return val
            except ValueError:return ""
        until=data.get("until",0)
        if type(until) not in (int,float) or not 0<=until<10**12:until=0
        return cls(tag("read"),tag("snoozed"),until,tag("skipped"))

    def as_dict(self):
        return dict(read=self.read,snoozed=self.snoozed,until=self.until,skipped=self.skipped)

    def unread(self,tag,now=None):
        now=time.time() if now is None else now
        if self.skipped==tag:return False
        if self.snoozed==tag:return now>=self.until
        return self.read!=tag

    def mark_read(self,tag):
        self.read=tag
        if self.snoozed==tag:self.snoozed="";self.until=0

    def remind(self,tag,now=None):
        self.snoozed=tag;self.until=(time.time() if now is None else now)+SNOOZE_SECONDS
        if self.skipped==tag:self.skipped=""

    def skip(self,tag):
        self.skipped=tag
        if self.snoozed==tag:self.snoozed="";self.until=0

    def mode(self,tag,now=None):
        if self.skipped==tag:return "skipped"
        if self.snoozed==tag and (time.time() if now is None else now)<self.until:return "snoozed"
        return ""
