"""Repérage local. Les intervalles utilisent des indices Unicode Python [début, fin[."""
from __future__ import annotations

import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

PROFILES = {
    "copies": "Correction de copies", "bulletins": "Bulletins scolaires",
    "familles": "Courriers aux familles", "administratif": "Documents administratifs",
    "statistiques": "Statistiques collectives", "maximal": "Protection maximale",
}
TYPES = frozenset("ELEVE PERSONNE PARENT ENSEIGNANT INE COMPTE EMAIL TELEPHONE ADRESSE NAISSANCE DATE AGE DUREE ETABLISSEMENT CLASSE GROUPE MEDICAL FAMILLE DISCIPLINE ADMINISTRATIF INDIRECT LIEU".split())
SENSITIVE_TYPES = frozenset({"MEDICAL", "FAMILLE", "DISCIPLINE", "ADMINISTRATIF", "INDIRECT"})
NAME_TYPES = {"ELEVE", "PARENT", "ENSEIGNANT", "PERSONNE"}
NAME = r"[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿA-ZÀ-ÖØ-Þ]*(?:[-’'][A-Za-zÀ-ÖØ-öø-ÿ]+)*"
WORD = r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:[-’'][A-Za-zÀ-ÖØ-öø-ÿ]+)*"
PARTICLE = r"(?:(?:de|du|des|la|le|van)[ \t]+){0,3}"
FULL = rf"{NAME}(?:[ \t]+{PARTICLE}{NAME}){{0,3}}"
MONTH = r"(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre)"
DATE = rf"(?:\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}[./-]\d{{1,2}}[./-](?:\d{{4}}|\d{{2}})|\d{{1,2}}(?:er)?[ \t]+{MONTH}[ \t]+\d{{4}})"
FIRST_NAMES = """Adèle Adrien Alice Aïcha Amine Ana Anaïs Antoine Aya Camille Chloé Emma
Enzo Fatou Gabriel Hugo Inès Jade Jules Léa Léo Léon Lina Lola Louis Lucas Lucie Louise
Maëlle Manon Marie Maya Mohamed Nathan Nina Noé Nora Nour Paul Raphaël Romy Sami Sarah
Sofia Thomas Yanis Yasmine Zoé""".split()
CAPTURE = r"[^\n;.!?\t|]{1,140}"
# Scoped case folding keeps proper-name capitals significant.
def rx(expr):
    return re.compile(expr, re.UNICODE)

def label(words, value):
    return rf"(?i:\b(?:{words})\b)[ \t]*(?:[:=][ \t]*)?(?P<v>{value})"

RULES = [
    ("EMAIL", rx(r"(?i)(?<![\w.+%-])[\w.+%-]+@[\w.-]+\.[a-z]{2,}(?!\w)")),
    ("TELEPHONE", rx(r"(?<!\w)(?:(?:\+33|0033)[ .-]?(?:\(0\)[ .-]?)?|0)[1-9](?:[ .-]?\d{2}){4}(?!\d)")),
    ("INE", rx(r"(?i)\b(?:\d{9}[A-Z]{2}|\d{10}[A-Z])\b")),
    ("COMPTE", rx(label(r"(?:identifiant|login|compte)(?:[ \t]+(?:ENT|Moodle|ÉcoleDirecte))?|Moodle|ENT|ÉcoleDirecte", r"[\w@.+-]+\b"))),
    ("ADMINISTRATIF", rx(label(r"(?:n[°o]|numéro|référence|identifiant)[ \t]+(?:de[ \t]+)?(?:dossier|allocataire|sécurité sociale)|matricule|IBAN", r"[A-Za-z0-9][A-Za-z0-9/_-]{2,}"))),
    ("ADMINISTRATIF", rx(r"(?i)\bFR\d{2}(?:[ \t]?[0-9a-z]){23}\b")),
    ("NAISSANCE", rx(label(r"né(?:e)?(?:[ \t]+le)?|date de naissance|naissance", rf"(?i:{DATE})"))),
    ("DATE", rx(rf"(?i)\b{DATE}\b")),
    ("AGE", rx(r"(?i)\b\d{1,3}(?:[,.]\d+)?[ \t]+ans?\b")),
    ("DUREE", rx(r"(?i)\b\d{1,4}[ \t]+(?:jours?|semaines?|mois|heures?)\b")),
    ("CLASSE", rx(r"(?i)\b(?:[3-6](?:[èe]me|e|ᵉ)|[3-6](?=[A-Z])|2(?:nde|de)|1(?:ère|ere|re)|T(?:le)|terminale|seconde|première)[ \t]*[-]?[ \t]*(?-i:[A-Z])(?:\d)?\b")),
    ("CLASSE", rx(label(r"classe(?:[ \t]+de)?", r"(?i:[3-6](?:[èe]me|e|ᵉ)|2(?:nde|de)|1(?:ère|ere|re)|terminale|seconde|première)\b"))),
    ("GROUPE", rx(label(r"groupe", r"[A-ZÀ-ÖØ-Þ0-9][\w-]*(?:[ \t]+\d+)?"))),
    ("ADRESSE", rx(rf"(?i:\b\d{{1,4}}[ \t]*(?:bis|ter)?[ \t]*,?[ \t]*(?:rue|avenue|boulevard|allée|chemin|impasse|route|place|cours)\b)[ \t]+(?:{PARTICLE}|d[’']){FULL}(?:[ \t]*,?[ \t]+\d{{5}}[ \t]+{FULL})?")),
    ("ETABLISSEMENT", rx(rf"(?i:\b(?:collège|lycée|école|institut|campus)\b)[ \t]+{PARTICLE}{FULL}")),
    ("PARENT", rx(label(r"père|mère|parent|tutrice|tuteur|responsable légale?", FULL))),
    ("ENSEIGNANT", rx(label(r"professeur(?:e)?|enseignant(?:e)?|professeur principal", FULL))),
    ("ELEVE", rx(label(r"élève|candidat(?:e)?", FULL))),
    ("PERSONNE", rx(rf"(?i:\b(?:Mme|Mlle|Monsieur|Madame|M\.))[ \t]+(?P<v>{FULL})")),
    ("MEDICAL", rx(rf"(?i)\b(?:allerg(?:ie|ique)s?|asthm(?:e|atique)|diab[èé]t(?:e|ique)|épilepsie|handicap|traitement médical|PAI|PAP)\b(?:[ \t]*[:=]?[ \t]*{CAPTURE})?")),
    ("FAMILLE", rx(rf"(?i)\b(?:garde alternée|parents (?:séparés|divorcés)|famille d’accueil|placement familial|situation familiale)\b(?:[ \t]*[:=]?[ \t]*{CAPTURE})?")),
    ("DISCIPLINE", rx(rf"(?i)\b(?:exclusion|retenue|sanction|conseil de discipline|avertissement disciplinaire)\b(?:[ \t]*[:=]?[ \t]*{CAPTURE})?")),
    ("INDIRECT", rx(rf"(?i)\b(?:seul(?:e)? (?:élève|finaliste)|unique (?:élève|lauréat(?:e)?)|champion(?:ne)? (?:régional(?:e)?|de France))\b(?:[ \t]*{CAPTURE})?")),
    ("LIEU", rx(label(r"commune|ville|lieu de naissance", FULL))),
]
FIRST = "|".join(sorted(FIRST_NAMES, key=len, reverse=True))
NAME_RULE = rx(rf"(?<![\w’'-])(?i:{FIRST})(?:[ \t]+{PARTICLE}{NAME}){{0,3}}(?![\w’'-])")
CONTEXT_RISK = rx(r"(?i)\b(?:dossier (?:administratif|sensible)|fiche (?:sanitaire|médicale)|certificat médical|disciplinaire|informations médicales|santé|signalement|confidentiel)\b")
PLACEHOLDER = rx(r"(?<!\w)(?:" + "|".join(sorted(TYPES)) + r")_\d{3,}(?!\w)")

def norm(value):
    return unicodedata.normalize("NFC", value.casefold()).replace("’", "'")

@lru_cache(maxsize=1)
def _load_ner(directory):
    if not Path(directory).is_absolute() or not Path(directory).is_dir():
        raise ValueError("Le répertoire du modèle NER configuré est indisponible.")
    try:
        import spacy
        model = spacy.load(Path(directory))
        if model.lang != "fr" or "ner" not in model.pipe_names:
            raise ValueError("Modèle NER français requis.")
        return model
    except Exception:
        raise ValueError("Chargement du modèle NER local impossible.") from None

def _roster_hits(text, roster):
    """Trie de mots. Aucun code ni motif regex fourni par l'utilisateur n'est exécuté."""
    if len(roster) > 5000 or any(not isinstance(s, str) or len(s) > 200 for s in roster):
        raise ValueError("Liste locale trop volumineuse ou incorrecte.")
    trie = {}
    for entry in roster:
        parts = re.findall(WORD, entry)
        if not parts:
            continue
        node = trie
        for part in parts:
            node = node.setdefault(norm(part), {})
        node[None] = True
    words = list(re.finditer(WORD, text))
    for i, first in enumerate(words):
        node = trie
        for j in range(i, len(words)):
            current = words[j]
            if j > i and not re.fullmatch(r"[ \t]+", text[words[j-1].end():current.start()]):
                break
            node = node.get(norm(current.group()))
            if node is None:
                break
            if None in node:
                yield first.start(), current.end()

COLUMN_TYPES = {
    "élève": "ELEVE", "élèves": "ELEVE", "nom": "PERSONNE", "prénom": "PERSONNE",
    "nom prénom": "PERSONNE", "responsable légal": "PARENT", "enseignant": "ENSEIGNANT",
    "ine": "INE", "classe": "CLASSE", "groupe": "GROUPE", "adresse": "ADRESSE",
    "naissance": "NAISSANCE", "date de naissance": "NAISSANCE", "email": "EMAIL",
    "courriel": "EMAIL", "téléphone": "TELEPHONE", "ent": "COMPTE", "moodle": "COMPTE",
    "établissement": "ETABLISSEMENT", "matricule": "ADMINISTRATIF",
}

def _table_hits(text):
    columns = ()
    separator = None
    offset = 0
    for line in text.splitlines(keepends=True):
        raw = line.rstrip("\r\n")
        sep = "\t" if "\t" in raw else ";" if ";" in raw else None
        cells = raw.split(sep) if sep else []
        headers = [COLUMN_TYPES.get(norm(cell.strip())) for cell in cells]
        if cells and any(headers) and all(t or re.search(r"(?i)\b(?:note|sur 20|score)\b", cell) or norm(cell.strip()) in
                {"note", "score", "matière", "commentaire", "appréciation", "moyenne"} for t, cell in zip(headers,cells)):
            columns, separator = headers, sep
        elif sep and sep == separator and len(cells) == len(columns):
            pos = offset
            for typ, cell in zip(columns, cells):
                if typ and cell.strip():
                    a = pos + len(cell) - len(cell.lstrip())
                    yield a, a + len(cell.strip()), typ
                pos += len(cell) + 1
        else:
            columns, separator = (), None
        offset += len(line)

def detect(text: str, roster: list[str] | None = None) -> list[dict]:
    found = []
    def add(a, b, typ, source, priority):
        while b > a and text[b-1].isspace():
            b -= 1
        if b > a:
            found.append((a, b, priority, typ, source))
    for a, b, typ in _table_hits(text):
        add(a, b, typ, "colonne", 27)
    for typ, pattern in RULES:
        for match in pattern.finditer(text):
            start, end = match.span("v") if "v" in pattern.groupindex else match.span()
            if typ in NAME_TYPES and text[start:end].casefold() in {"note", "score", "classe", "nom", "prénom", "élève"}:
                continue
            add(start, end, typ, "règle", 30 if typ in SENSITIVE_TYPES else (15 if typ in {"DATE", "PERSONNE"} else 20))
    for match in NAME_RULE.finditer(text):
        add(*match.span(), "PERSONNE", "prénoms", 10)
    if roster:
        for start, end in _roster_hits(text, roster):
            add(start, end, "ELEVE", "liste locale", 25)
    directory = os.getenv("EDUPRIVACY_NER_MODEL")
    if directory:
        model = _load_ner(directory)
        try:
            doc = model(text)
        except Exception:
            raise ValueError("Analyse NER incomplète. Export bloqué.") from None
        for ent in doc.ents:
            typ = {"PER":"PERSONNE", "PERSON":"PERSONNE", "ORG":"ETABLISSEMENT", "LOC":"LIEU", "GPE":"LIEU"}.get(ent.label_)
            if typ:
                add(ent.start_char, ent.end_char, typ, "NER local", 12)
    # Couvrir l'union des chevauchements. Une portion de nom ou d'adresse ne doit
    # pas redevenir visible parce qu'une règle plus précise couvre l'autre portion.
    result = []
    for a, b, priority, typ, source in sorted(found):
        if result and a < result[-1]["end"]:
            item = result[-1]
            if item["start"] <= a and b <= item["end"] and (a,b) != (item["start"],item["end"]):
                continue
            if priority > item["_p"] or (a == item["start"] and b > item["end"]):
                item.update(type=typ, source=source, _p=priority)
            item["end"] = max(b, item["end"])
        else:
            result.append(dict(start=a, end=b, type=typ, source=source, confidence=None, _p=priority))
    for item in result:
        del item["_p"]
    return result

def validate_spans(text, spans):
    if not isinstance(spans, (list, tuple)) or len(spans) > 50000:
        raise ValueError("Liste de détections invalide.")
    checked = []
    for s in spans:
        if not isinstance(s, dict):
            raise ValueError("Détection invalide.")
        a, b, typ = s.get("start"), s.get("end"), s.get("type")
        if type(a) is not int or type(b) is not int or not isinstance(typ,str) or typ not in TYPES or not 0 <= a < b <= len(text):
            raise ValueError("Emplacement ou type de détection invalide.")
        checked.append(dict(start=a, end=b, type=typ))
    checked.sort(key=lambda s: s["start"])
    if any(x["end"] > y["start"] for x, y in zip(checked, checked[1:])):
        raise ValueError("Deux détections se chevauchent.")
    return checked

def requires_local(text, spans, profile):
    return profile in {"administratif", "maximal"} or bool(CONTEXT_RISK.search(text)) or any(s["type"] in SENSITIVE_TYPES for s in spans)

def transform(text, spans, mode, mapping):
    if mode not in {"A", "B", "D"}:
        raise ValueError("Mode de transformation inconnu.")
    checked = validate_spans(text, spans)
    if mode == "B" and PLACEHOLDER.search(text):
        raise ValueError("Le texte contient déjà une référence réservée. Choisissez le masquage.")
    pieces, pos = [], 0
    by_value = {}
    counters = {}
    roles = {}
    if mode == "B":
        for alias, original in mapping.items():
            typ, suffix = alias.rsplit("_", 1)
            by_value[(typ, norm(original))] = alias
            if typ in NAME_TYPES - {"PERSONNE"}:
                roles.setdefault(norm(original), set()).add(typ)
            counters[typ] = max(counters.get(typ, 0), int(suffix))
        for s in checked:
            if s["type"] in NAME_TYPES - {"PERSONNE"}:
                original = text[s["start"]:s["end"]]
                roles.setdefault(norm(original), set()).add(s["type"])
    for s in checked:
        a, b, typ = s["start"], s["end"], s["type"]
        value = text[a:b]
        alias = "[MASQUÉ]"
        if mode == "B":
            identity = norm(value)
            if typ == "PERSONNE" and len(roles.get(identity, ())) == 1:
                typ = next(iter(roles[identity]))
            key = (typ, identity)
            alias = by_value.get(key)
            if alias is None and typ in NAME_TYPES and len(roles.get(identity, ())) == 1:
                alias = by_value.get(("PERSONNE", identity))
            if alias is None:
                counters[typ] = counters.get(typ, 0) + 1
                alias = f"{typ}_{counters[typ]:03d}"
                by_value[key] = alias
                mapping[alias] = value
        pieces.extend((text[pos:a], alias))
        pos = b
    pieces.append(text[pos:])
    return "".join(pieces)

def restore(text, mapping):
    return PLACEHOLDER.sub(lambda match: mapping.get(match.group(), match.group()), text)
