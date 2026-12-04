import io
from pathlib import Path
import shutil
import subprocess
import zipfile

import pytest
from PIL import Image, PngImagePlugin
from openpyxl import Workbook

from backend.extract import ExtractionError, extract

TEXT = "Élève fictive Alice Martin"


def docx(extra="", hidden_style=False):
    data = io.BytesIO()
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    with zipfile.ZipFile(data,"w") as z:
        z.writestr("word/document.xml", f'<w:document {ns}><w:body><w:p><w:r><w:t>{TEXT}</w:t></w:r>{extra}</w:p></w:body></w:document>')
        z.writestr("word/header1.xml", f'<w:hdr {ns}><w:p><w:r><w:t>Classe de seconde</w:t></w:r></w:p></w:hdr>')
        z.writestr("docProps/core.xml", "<author>SecretAuteur</author>")
        if hidden_style:
            z.writestr("word/styles.xml", f'<w:styles {ns}><w:vanish/></w:styles>')
    return data.getvalue()


def spreadsheet(change=None):
    book = Workbook()
    sheet = book.active
    sheet.title = "SecretOnglet"
    sheet.append(["Élève", "Note"])
    sheet.append(["Alice Martin", 17])
    if change:
        change(sheet)
    data = io.BytesIO()
    book.save(data)
    return data.getvalue()


def ocr_ready():
    if not shutil.which("tesseract"):
        return False
    return "fra" in subprocess.run(["tesseract","--list-langs"], capture_output=True,text=True).stdout.splitlines()


requires_ocr = pytest.mark.skipif(not ocr_ready(), reason="Modèle français Tesseract requis")


def scan(fmt):
    data = io.BytesIO()
    img = Image.open(Path(__file__).parents[1] / "corpus" / "scan-fictif.png")
    props = PngImagePlugin.PngInfo()
    props.add_text("author","SecretAuteur")
    img.save(data, fmt, resolution=200, pnginfo=props)
    return data.getvalue()


def text_pdf():
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
    writer = PdfWriter()
    page = writer.add_blank_page(450, 180)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"):writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 24 Tf 35 90 Td (Alice Martin) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.add_metadata({"/Author":"SecretAuteur"})
    data=io.BytesIO()
    writer.write(data)
    return data.getvalue()


def test_utf8_csv():
    assert extract("s.txt",TEXT.encode()) == TEXT
    assert extract("s.csv",'Nom;Note\n"Martin, Alice";17'.encode()) == "Nom\tNote\nMartin, Alice\t17"


def test_word_text_header_and_metadata():
    assert extract("s.docx",docx()) == TEXT+"\nClasse de seconde"


@pytest.mark.parametrize("source",[docx("<w:drawing/>"),docx("<w:ins/>"), docx(hidden_style=True)])
def test_word_conflicting_content_blocks(source):
    with pytest.raises(ExtractionError):
        extract("s.docx",source)


def test_excel_raw_values_only():
    assert extract("s.xlsx",spreadsheet()) == "[Feuille 1]\nÉlève\tNote\nAlice Martin\t17"


@pytest.mark.parametrize("change",[
    lambda s: setattr(s.row_dimensions[2],"hidden",True),
    lambda s: setattr(s.column_dimensions["A"],"hidden",True),
    lambda s: setattr(s["B2"],"value","=SUM(B1:B1)"),
    lambda s: setattr(s["A2"],"number_format",";;;")])
def test_excel_unresolved_content_blocks(change):
    with pytest.raises(ExtractionError):
        extract("s.xlsx",spreadsheet(change))


@pytest.mark.parametrize("name,data",[("s.docm",b"text"),("s.txt",b"\x00hi"),("s.docx",b"PK"),("s.pdf",b"%PDF-1.6"),("s.png",b"none"),("s.txt",b"")])
def test_invalid_blocks(name,data):
    with pytest.raises(ExtractionError):
        extract(name,data)


@requires_ocr
@pytest.mark.parametrize("ext,fmt",[("pdf","PDF"),("png","PNG"),("jpg","JPEG")])
def test_french_ocr_no_metadata(ext,fmt,monkeypatch):
    monkeypatch.setenv("EDUPRIVACY_OCR_LANG","fra")
    assert extract("scan."+ext,scan(fmt)).strip() == TEXT


@requires_ocr
def test_pdf_text_no_metadata():
    assert extract("s.pdf",text_pdf()).strip() == "Alice Martin"


def test_missing_ocr_blocks(monkeypatch):
    monkeypatch.setenv("EDUPRIVACY_OCR_LANG","zzz")
    with pytest.raises(ExtractionError,match="OCR"):
        extract("s.png",scan("PNG"))


def test_xml_entities_and_external_refs_block():
    for path,body in [("docProps/app.xml",'<!DOCTYPE x><x/>'),("_rels/.rels",'<Relationships><Relationship TargetMode="External"/></Relationships>')]:
        data=io.BytesIO(docx())
        with zipfile.ZipFile(data,"a") as z:
            z.writestr(path,body)
        with pytest.raises(ExtractionError):
            extract("s.docx",data.getvalue())


def test_large_file_rejected_before_decode():
    with pytest.raises(ExtractionError):
        extract("x.txt",b"A"*(8*1024**2+1))
