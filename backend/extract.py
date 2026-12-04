"""Extraction locale dans un processus éphémère. Le seul résultat est du texte Unicode."""
import csv
from contextlib import closing
import io
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_BYTES = 8 * 1024 * 1024
MAX_TEXT = 150_000
MAX_PIXELS = 14_000_000
SUPPORTED = {".txt", ".csv", ".xlsx", ".docx", ".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


class ExtractionError(ValueError):
    """Le texte est inutilisable. Les messages publics ne contiennent aucune donnée importée."""


def checked(text):
    if not text.strip():
        raise ExtractionError("Document vide ou illisible.")
    if len(text) > MAX_TEXT:
        raise ExtractionError("Le texte dépasse 150 000 caractères.")
    if any(unicodedata.category(c) in {"Cc", "Cf", "Cs"} and c not in "\t\r\n" for c in text) or "\ufffd" in text:
        raise ExtractionError("Le document contient des caractères invisibles ou illisibles. Corrigez la source.")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def extract(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ExtractionError("Format non pris en charge.")
    if not data or len(data) > MAX_BYTES:
        raise ExtractionError("Le fichier doit contenir entre 1 octet et 8 Mio.")
    try:
        # No client filename on disk or in a process argument.
        proc = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), suffix],
                              input=data, capture_output=True, timeout=100, check=False)
        if proc.returncode:
            raise ExtractionError("Extraction interrompue. Vérifiez le format et la taille.")
        response = json.loads(proc.stdout)
        if "error" in response:
            raise ExtractionError(response["error"])
        return checked(response["text"])
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        raise ExtractionError("Le service local d’extraction n’a pas terminé.") from exc


def xml(z, path):
    raw = z.read(path)
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper() or "\x00" in text:
        raise ExtractionError("XML non autorisé dans le document.")
    return ET.fromstring(text)


def package(data, suffix):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        parts = z.infolist()
        names = z.namelist()
        if len(parts) > 500 or len(set(names)) != len(names) or sum(p.file_size for p in parts) > 32*1024**2:
            raise ExtractionError("Archive trop volumineuse ou ambiguë.")
        if any(p.flag_bits & 1 or p.file_size > 12*1024**2 or p.filename.startswith(("/", "\\")) or ".." in p.filename.split("/") for p in parts):
            raise ExtractionError("Archive protégée ou structure non autorisée.")
        # Parse XML before handing the package to any third-party parser.
        for n in names:
            if n.lower().endswith((".xml", ".rels")):
                root = xml(z, n)
                if n.endswith(".rels") and any(rel.get("TargetMode") == "External" for rel in root):
                    raise ExtractionError("Le document contient une référence externe. Supprimez-la avant import.")
        if suffix == ".docx":
            return word(z)
        return workbook(z, data)


def word(z):
    if "word/document.xml" not in z.namelist():
        raise ExtractionError("Document Word invalide.")
    names = [n for n in z.namelist() if n.startswith("word/") and not n.endswith("/")]
    # Supported text parts plus inert styles, properties and package relationships.
    content = r"word/(document|header\d+|footer\d+|footnotes|endnotes)\.xml"
    inert = r"word/(styles(WithEffects)?|settings|webSettings|fontTable|numbering)\.xml|word/theme/theme\d+\.xml|word/_rels/[^/]+\.rels"
    if any(not re.fullmatch(content+"|"+inert, n) for n in names):
        raise ExtractionError("Word contient un objet, une annotation ou une partie non prise en charge.")
    forbidden = {"ins","del","moveFrom","moveTo","fldSimple","fldChar","instrText","drawing","object","pict","altChunk","sdt","vanish","webHidden","sym","txbxContent","subDoc","AlternateContent","delText","dataBinding","commentRangeStart","commentReference"}
    for n in names:
        if n.endswith(("styles.xml", "stylesWithEffects.xml")) and any(
                elem.tag in {W+"vanish", W+"webHidden"} for elem in xml(z,n).iter()):
            raise ExtractionError("Un style de texte masqué est présent. Aplatissez le document.")
    out = []
    for n in sorted(names, key=lambda p: p != "word/document.xml"):
        if not re.fullmatch(content, n):
            continue
        tree = xml(z, n)
        for node in tree.iter():
            if node.tag.rsplit("}",1)[-1] in forbidden:
                raise ExtractionError("Word contient un champ, un objet ou du texte masqué ou révisé. Aplatissez-le en PDF.")
        for p in tree.iter(W+"p"):
            out.append("".join((e.text or "") if e.tag == W+"t" else "\t" if e.tag == W+"tab" else "\n"
                               for e in p.iter() if e.tag in {W+"t",W+"tab",W+"br",W+"cr"}))
    return "\n".join(out)


def workbook(z, data):
    from openpyxl import load_workbook
    names = z.namelist()
    allowed = r"xl/(workbook|styles|sharedStrings)\.xml|xl/theme/theme\d+\.xml|xl/worksheets/sheet\d+\.xml|xl/_rels/workbook\.xml\.rels"
    if "xl/workbook.xml" not in names or any(n.startswith("xl/") and not n.endswith("/") and not re.fullmatch(allowed,n) for n in names):
        raise ExtractionError("Le classeur contient un objet, un commentaire ou une partie non prise en charge.")
    for name in names:
        if not re.fullmatch(r"xl/worksheets/sheet\d+\.xml", name):
            continue
        root = xml(z, name)
        forbidden = {"extLst","drawing","legacyDrawing","oleObjects","controls","tableParts","hyperlinks","headerFooter","autoFilter","dataValidations","conditionalFormatting"}
        if any(e.tag.rsplit("}",1)[-1] in forbidden or e.tag == X+"f" for e in root.iter()):
            raise ExtractionError("Le classeur contient des formules, des filtres ou des données annexes. Créez une copie de valeurs.")
    wb = load_workbook(io.BytesIO(data), data_only=False, keep_links=False)
    lines = []
    cell_count = 0
    for index, sheet in enumerate(wb.worksheets, start=1):
        if sheet.sheet_state != "visible" or any(d.hidden for d in sheet.row_dimensions.values()) or any(d.hidden for d in sheet.column_dimensions.values()):
            raise ExtractionError("Des feuilles, colonnes ou lignes sont masquées. Examinez une copie visible.")
        if sheet.max_row > 5000 or sheet.max_column > 128:
            raise ExtractionError("La feuille dépasse 5 000 lignes ou 128 colonnes.")
        cell_count += sheet.max_row*sheet.max_column
        if cell_count > 60_000:
            raise ExtractionError("Le classeur dépasse 60 000 cellules.")
        # Strip sheet names (may contain identities) and never copy style/number-format strings.
        lines.append(f"[Feuille {index}]")
        for row in sheet.iter_rows():
            if any(cell.data_type in ("e","f") or cell.number_format.replace(" ","") == ";;;" for cell in row):
                raise ExtractionError("Le classeur contient une erreur, une formule ou une cellule masquée.")
            values = [str(c.value) if c.value is not None else "" for c in row]
            if any(values):
                lines.append("\t".join(values))
    wb.close()
    return "\n".join(lines)


def ocr(image):
    from PIL import Image, ImageOps
    image = ImageOps.exif_transpose(image)
    # Normalize to an opaque white background, discard properties on encoding.
    rgba = image.convert("RGBA")
    flat = Image.new("RGB", rgba.size, "white")
    flat.paste(rgba, mask=rgba.getchannel("A"))
    blob = io.BytesIO()
    flat.save(blob, format="PNG")
    lang = os.environ.get("EDUPRIVACY_OCR_LANG", "fra")
    if not re.fullmatch(r"[a-z]{3}(\+[a-z]{3}){0,2}", lang):
        raise ExtractionError("Langue OCR locale mal configurée.")
    try:
        run = subprocess.run(["tesseract", "stdin", "stdout", "-l", lang, "-c", "tessedit_create_tsv=1"], input=blob.getvalue(),
                             capture_output=True, timeout=18, check=False,
                             env={**os.environ,"OMP_THREAD_LIMIT":"1"})
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ExtractionError("OCR indisponible ou délai dépassé. Vérifiez Tesseract et le document.") from exc
    if run.returncode:
        raise ExtractionError("Échec OCR. Vérifiez le modèle de langue Tesseract installé.")
    words = csv.DictReader(io.StringIO(run.stdout.decode("utf-8")), delimiter="\t", quoting=csv.QUOTE_NONE)
    rows = {}
    for w in words:
        if w["level"] != "5" or not (w["text"] or "").strip():
            continue
        if float(w["conf"]) < 65:
            raise ExtractionError("Au moins un mot est incertain à l’OCR. Fournissez une image plus nette ou un texte vérifié.")
        row = tuple(w[k] for k in ("block_num","par_num","line_num"))
        rows.setdefault(row, []).append(w["text"])
    if not rows:
        raise ExtractionError("Aucun texte lisible sur une page ou une image.")
    return "\n".join(" ".join(row) for row in rows.values())


def photo(data):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    with Image.open(io.BytesIO(data)) as image:
        if image.format not in {"JPEG","PNG","TIFF","BMP","WEBP"} or getattr(image, "n_frames", 1) != 1 or image.width*image.height > MAX_PIXELS:
            raise ExtractionError("Image trop grande, animée ou multipage.")
        return ocr(image)


def pdf(data):
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(io.BytesIO(data), strict=True)
    if reader.is_encrypted or not 1 <= len(reader.pages) <= 24:
        raise ExtractionError("PDF chiffré, vide ou supérieur à 24 pages.")
    catalog = reader.trailer["/Root"]
    if any(k in catalog for k in ("/AcroForm","/Names","/OCProperties","/OpenAction","/AA","/Collection")):
        raise ExtractionError("PDF interactif, avec pièce jointe, calques ou formulaire. Aplatissez-le avant import.")
    lines = []
    raster = None
    basic = set(b"BT ET Tf Tm Td TD T* Tj TJ ' \" Tc TL Tw Tz Ts Tr cm q Q rg g RG G k K".split())
    try:
        for i,page in enumerate(reader.pages):
            if page.get("/Annots") or "/AA" in page:
                raise ExtractionError("Page PDF avec annotations ou actions. Aplatissez-la avant import.")
            stream = page.get_contents()
            ops = ContentStream(stream, reader).operations if stream is not None else []
            plain = all(op in basic and not (op == b"Tr" and args != [0]) for args,op in ops)
            text = page.extract_text() if plain else ""
            import pypdfium2
            if raster is None:
                raster = pypdfium2.PdfDocument(data)
            with closing(raster[i]) as rendered:
                width,height = rendered.get_size()
                scale = 200/72
                if min(width,height)<=0 or not math.isfinite(width*height) or math.ceil(width*scale)*math.ceil(height*scale)>MAX_PIXELS:
                    raise ExtractionError("Page PDF trop grande pour l’OCR.")
                bitmap = rendered.render(scale=scale, grayscale=True, draw_annots=False)
                try:
                    visible = ocr(bitmap.to_pil())
                finally:
                    bitmap.close()
            if plain and text.strip():
                # Even in a text-only stream, clipping, off-page positioning or white text
                # can hide an identity. Never export native text which is absent on screen.
                if "".join(text.split()) != "".join(visible.split()):
                    raise ExtractionError("Le texte PDF et sa lecture visuelle divergent. Vérifiez une copie aplatie.")
            else:
                text = visible
            lines.append(text)
    finally:
        if raster is not None:
            raster.close()
    return "\n\n".join(lines)


def parse(suffix, data):
    if suffix in (".txt",".csv"):
        text = checked(data.decode("utf-8-sig"))
        if suffix == ".txt":
            return text
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=";,\t")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(io.StringIO(text), dialect, strict=True))
        if not rows or len({len(r) for r in rows if r}) != 1:
            raise ExtractionError("Tableau CSV irrégulier. Vérifiez les colonnes.")
        return "\n".join("\t".join(row) for row in rows)
    if suffix in (".docx",".xlsx"):
        return package(data,suffix)
    if suffix == ".pdf":
        return pdf(data)
    return photo(data)


if __name__ == "__main__":
    try:
        if sys.platform.startswith("linux"):
            import resource
            resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
            resource.setrlimit(resource.RLIMIT_CPU,(48,50))
            resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        result = {"text": checked(parse(sys.argv[1], sys.stdin.buffer.read(MAX_BYTES+1)))}
    except ExtractionError as error:
        result = {"error": str(error)}
    except Exception:
        result = {"error":"Lecture incomplète. Vérifiez le format, l’encodage UTF-8 ou fournissez une copie aplatie."}
    sys.stdout.write(json.dumps(result, ensure_ascii=True))
