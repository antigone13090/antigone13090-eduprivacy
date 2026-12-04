"""Recrée les exemples fictifs avec les dépendances de test."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas

dest = Path(__file__).resolve().parents[1] / "corpus" / "exemples"
dest.mkdir(parents=True, exist_ok=True)
lines = ["Bulletin fictif", "Élève : Camille Brumelune", "Classe : 4e B",
         "Contact : camille.brumelune@example.org", "Physique : 15/20",
         "Camille justifie ses calculs et indique les unités."]
(dest / "bulletin.txt").write_text("\n".join(lines), encoding="utf-8")
rows = [["Élève", "Physique sur 20"], ["Camille Brumelune", 15], ["Samir Florelune", 13]]
(dest / "notes.csv").write_text("\n".join(";".join(map(str,row)) for row in rows), encoding="utf-8")
(dest / "liste-eleves.txt").write_text("\n".join(row[0] for row in rows[1:]), encoding="utf-8")
wb = Workbook()
for row in rows:
    wb.active.append(row)
wb.save(dest / "notes.xlsx")
doc = Document()
for line in lines:
    doc.add_paragraph(line)
doc.save(dest / "bulletin.docx")
pdf = Canvas(str(dest / "bulletin.pdf"), pagesize=(595,842))
for i, line in enumerate(lines):
    pdf.drawString(60, 780-26*i, line)
pdf.save()
img = Image.new("RGB", (1600,720), "white")
draw = ImageDraw.Draw(img)
font = ImageFont.truetype("DejaVuSans.ttf", 46)
scan_lines = ["Bulletin scolaire", "Camille Brumelune", "Physique : 15/20", "Progrès en électricité."]
for i,line in enumerate(scan_lines):
    draw.text((40, 35+i*94), line, font=font, fill="black")
img.save(dest / "bulletin-scan.png")
scan = Canvas(str(dest / "bulletin-scan.pdf"),pagesize=(800,360))
scan.drawImage(str(dest / "bulletin-scan.png"), 0,0,width=800,height=360)
scan.save()
