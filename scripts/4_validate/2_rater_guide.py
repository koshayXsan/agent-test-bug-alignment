# Step 4.2: build the rater guide PDF (sections A and B of docs/labeling_prompt.md).
# Input: docs/labeling_prompt.md. Output: docs/rater_guide.pdf (refuses to overwrite).
# Run from the project root: python3 scripts/4_validate/2_rater_guide.py
import re
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "docs/rater_guide.pdf"
if GUIDE.exists():
    sys.exit("Stopped: docs/rater_guide.pdf already exists (the guide the rater used). Nothing written.")
src=open(ROOT / "docs/labeling_prompt.md").read()
ss=getSampleStyleSheet(); B=ParagraphStyle("b",parent=ss["BodyText"],fontSize=9.5,leading=12.5)
S=ParagraphStyle("s",parent=B,fontSize=8.5,leading=10.5); H=ss["Heading2"]; H.fontSize=12; H.spaceBefore=8
def md(t): t=t.replace("&","&amp;").replace("<","&lt;"); t=re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",t); t=re.sub(r"`(.+?)`",r"<i>\1</i>",t); return re.sub(r"\*(.+?)\*",r"<i>\1</i>",t)
st=[Paragraph("Rater guide: round-2 blind labeling sheet",ss["Title"])]
st+= [Paragraph("How to do it",H)]
for i,s in enumerate([
 "Open <b>blind_r2.xlsx</b>. It has 3 tabs: README, Tests (60 rows), Bugs (80 rows).",
 "Work alone. Do not open any other label sheet, answer key or AI output, and do not use an AI tool.",
 "<b>Tests tab:</b> read the test source. In <b>Component</b>, pick ONE component from the dropdown (section B).",
 "<b>Bugs tab:</b> read message, files and diff. In <b>Real bug fix?</b> pick Yes or No (section A). If Yes, pick ONE <b>Component</b> (section B). If No, leave Component empty.",
 "If unsure, still pick your best answer and write a short note in <b>notes</b>. Leave no row empty.",
 "Save as <b>blind_r2_rater.xlsx</b> (keep the original blank file too) and send it back to Josh."],1):
    st.append(Paragraph(f"{i}. {s}",B))
a=src.split("### A. Bugs only: is this a real bug fix?")[1].split("### B.")[0]
b=src.split("### B. Component (tests: always; bugs: only if YES)")[1].split("### C.")[0]
def block(txt):
    out=[];rows=[];buf=[]
    def flush():
        for p in buf: out.append(Paragraph(md(p),B))
        buf.clear()
    def tbl():
        t=Table([[Paragraph(md(x),S) for x in r] for r in rows],colWidths=[110,370])
        t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.4,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DDE7F3")),("VALIGN",(0,0),(-1,-1),"TOP")]))
        out.extend([t,Spacer(1,4)]); rows.clear()
    prev_blank=True
    for ln in txt.splitlines():
        ln=ln.lstrip(">").strip()
        if ln.startswith("|"):
            flush(); c=[x.strip() for x in ln.strip("|").split("|")]
            if not set(c[0])<=set("-"): rows.append(c)
            continue
        if rows: tbl()
        if not ln: prev_blank=True; continue
        if buf and not prev_blank and not re.match(r"^(\d+\. |\*\*|Answer|When)",ln): buf[-1]+=" "+ln
        else: buf.append(ln)
        prev_blank=False
    if rows: tbl()
    flush(); return out
st+=[Paragraph("A. Bugs only: is this a real bug fix?",H)]+block(a)
st+=[Paragraph("B. Component (tests: always; bugs: only if Yes)",H)]+block(b.replace(" (definitions unchanged from round 1)",""))
SimpleDocTemplate(str(GUIDE),pagesize=letter,leftMargin=50,rightMargin=50,topMargin=45,bottomMargin=45).build(st)
