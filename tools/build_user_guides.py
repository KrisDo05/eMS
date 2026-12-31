"""Regenerate the bundled manuals from docs/user_guides.json (ReportLab, DejaVu Sans).
Runtime does not require ReportLab. Font paths can be supplied via DEJAVU_DIR.
"""
import json, os
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
FONT=Path(os.environ.get("DEJAVU_DIR","/usr/share/fonts/truetype/dejavu"))
pdfmetrics.registerFont(TTFont("Guide",str(FONT/"DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("GuideBold",str(FONT/"DejaVuSans-Bold.ttf")))
W,H=A4
def draw(doc):
    color=doc["accent"]; pages=doc["chapters"]
    c=canvas.Canvas(str(ROOT/"docs"/doc["file"]),pagesize=A4,pageCompression=1)
    c.setTitle(doc["name"]+" | Hướng dẫn sử dụng");c.setAuthor("Engineering Master System")
    def rect(x,y,w,h,col):
        c.setFillColor(HexColor(col));c.rect(x,y,w,h,fill=1,stroke=0)
    def para(s,x,y,w,sz=10.5,leading=16,bold=False,fg="#263744"):
        style=ParagraphStyle("guide",fontName="GuideBold" if bold else "Guide",fontSize=sz,leading=leading,textColor=HexColor(fg),spaceAfter=0)
        p=Paragraph(escape(s),style);_,ht=p.wrap(w,1000);p.drawOn(c,x,y-ht);return y-ht
    for i,ch in enumerate(pages):
        c.bookmarkPage("ch"+str(i),fit="XYZ",left=0,top=H,zoom=1);c.addOutlineEntry(ch["title"],"ch"+str(i),0,False)
        rect(0,H-82,W,82,"#202D36");rect(0,H-85,W,3,color)
        para(doc["name"],42,H-23,170,24,27,True,"#FFFFFF")
        para(doc["subtitle"],42,H-53,W-84,10,12,False,"#DAE1E6")
        y=H-110
        y=para(f"CHƯƠNG {i+1:02d}  /  {doc['revision']}",42,y,W-84,9,13,True,color)-14
        y=para(ch["title"],42,y,W-84,25,32,True,"#202D36")-13
        y=para(ch["intro"],42,y,W-84,12,19,False,"#4B5D68")-24
        for j,section in enumerate(ch["sections"]):
            y=para(section["title"],42,y,W-84,13,19,True,"#202D36")-8
            for step in section["steps"]:
                rect(43,y-8,4,4,color)
                y=para(step,56,y,W-98,12,19)-8
            y-=12
        if ch.get("note"):
            style=ParagraphStyle("n",fontName="Guide",fontSize=11,leading=17,textColor=HexColor("#263744"))
            p=Paragraph(escape(ch["note"]),style);_,ht=p.wrap(W-112,500)
            rect(42,y-ht-35,W-84,ht+35,"#F0F4F5");rect(42,y-ht-35,3,ht+35,color)
            para("LƯU Ý",54,y-8,W-108,9,12,True,color);p.drawOn(c,54,y-25-ht)
            y-=ht+35
        assert y>48,(doc["name"],i+1,y)
        rect(42,38,W-84,1,"#CFD8DD")
        para(doc["revision"]+"  ·  01/01/2027",42,28,300,8,12,False,"#546572")
        c.setFont("GuideBold",8);c.setFillColor(HexColor("#546572"));c.drawRightString(W-42,20,f"{i+1:02d} / {len(pages):02d}")
        c.showPage()
    c.save()
if __name__=="__main__":
    for doc in json.loads((ROOT/"docs/user_guides.json").read_text(encoding="utf-8")):draw(doc)
