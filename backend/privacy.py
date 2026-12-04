"""Mécanismes sur grilles entières et comptabilité locale. Voir docs/mecanismes.md."""
import argparse
import os
import re
import secrets
import sqlite3
import unicodedata
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken


class PrivacyError(ValueError):
    """Message présentable sans contenu du document."""


DEFAULT_STATE = Path.home() / ".local" / "state" / "eduprivacy"
CAP_QUARTERS = 16
ALLOWED_EPS = {Fraction(1, 4), Fraction(1, 2), Fraction(1), Fraction(2)}
LEVELS = ("6e", "5e", "4e", "3e", "2nde", "1re", "terminale")
PUBLIC_ANCHOR = 2099 * 12 + 11
LOW_MONTH = 1900 * 12
DATE_SPAN = PUBLIC_ANCHOR - LOW_MONTH
MONTH_NAMES = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
               "aout", "septembre", "octobre", "novembre", "decembre")
MAX_ATTRIBUTES = 8


def state_directory():
    return Path(os.environ.get("EDU_PRIVACY_STATE", DEFAULT_STATE))


def initialize_ledger(directory):
    """Opération d'installation explicite. Une installation partielle bloque toute publication."""
    root = Path(directory) / "registre-v1"
    try:
        root.parent.mkdir(parents=True, exist_ok=True)
        try:
            root.mkdir(mode=0o700)
        except FileExistsError:
            budget_remaining(directory)  # validation seule, aucune réparation ni remise à zéro
            return
        cipher = Fernet.generate_key()
        with os.fdopen(os.open(root / "key", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:
            file.write(cipher)
            file.flush()
            os.fsync(file.fileno())
        with closing(sqlite3.connect(root / "ledger.db")) as db, db:
            db.execute("CREATE TABLE counter (id INTEGER PRIMARY KEY CHECK(id=1), seal BLOB NOT NULL)")
            db.execute("INSERT INTO counter VALUES(1, ?)", (Fernet(cipher).encrypt(b"0"),))
        (root / "ledger.db").chmod(0o600)
    except (OSError, sqlite3.Error) as exc:
        raise PrivacyError("Initialisation impossible. Faire vérifier le registre local.") from exc


def _debit(directory, quarters):
    root = Path(directory) / "registre-v1"
    try:
        cipher = Fernet((root / "key").read_bytes())
        uri = (root / "ledger.db").resolve().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT seal FROM counter WHERE id=1").fetchone()
            if row is None:
                raise InvalidToken
            spent = int(cipher.decrypt(row[0]))
            if not 0 <= spent <= CAP_QUARTERS:
                raise InvalidToken
            if spent + quarters > CAP_QUARTERS:
                raise PrivacyError("Budget global épuisé pour cette publication.")
            if quarters:
                sealed = cipher.encrypt(str(spent + quarters).encode("ascii"))
                db.execute("UPDATE counter SET seal=? WHERE id=1", (sealed,))
        return (CAP_QUARTERS - spent - quarters) / 4
    except PrivacyError:
        raise
    except (OSError, sqlite3.Error, ValueError, TypeError, InvalidToken) as exc:
        raise PrivacyError("Publication bloquée. Registre absent, inaccessible ou invalide.") from exc


def budget_remaining(directory):
    return _debit(directory, 0)


def _eps(value):
    # Liste close : aucune construction de grand rationnel à partir d'une chaîne
    # éventuellement reçue par HTTP.
    for eps in ALLOWED_EPS:
        if type(value) in (float, int, Fraction) and value == eps:
            return eps
        if isinstance(value, str) and value in {str(eps), str(float(eps))}:
            return eps
    raise PrivacyError("Epsilon doit valoir 0,25, 0,5, 1 ou 2.")


def _geometric(numer, denom, draw):
    # Nombre de succès avant le premier échec ; aucun logarithme flottant.
    count = 0
    while draw(denom) < numer:
        count += 1
    return count


def _laplace(value, sensitivity, epsilon, draw=secrets.randbelow):
    """Laplace discrète exacte, q = Δ/(Δ+ε)."""
    q = Fraction(sensitivity) / (sensitivity + epsilon)
    a, b = q.numerator, q.denominator
    return value + _geometric(a, b, draw) - _geometric(a, b, draw)


def _ordinal(value, epsilon, draw=secrets.randbelow):
    span = len(LEVELS) - 1
    q = Fraction(2 * span) / (2 * span + epsilon)
    # Poids proportionnels à q**distance ; b**span est le dénominateur commun.
    weights = []
    for index in range(len(LEVELS)):
        distance = abs(index - value)
        weights.append(q.numerator ** distance * q.denominator ** (span - distance))
    ticket = draw(sum(weights))
    for label, weight in zip(LEVELS, weights):
        if ticket < weight:
            return label
        ticket -= weight
    raise RuntimeError("Distribution catégorielle invalide.")


def _clip(value, low, high):
    return max(low, min(high, value))


def _date_month(raw):
    match = re.search(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)", raw)
    if match:
        year, month, day = map(int, match.groups())
    else:
        match = re.search(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)", raw)
        if match:
            day, month, year = map(int, match.groups())
        else:
            folded = "".join(c for c in unicodedata.normalize("NFD", raw.lower()) if not unicodedata.combining(c))
            match = re.search(r"\b(\d{1,2})(?:er)?\s+([a-z]+)\s+(\d{4})\b", folded)
            if not match or match[2] not in MONTH_NAMES:
                return None
            day, month, year = int(match[1]), MONTH_NAMES.index(match[2]) + 1, int(match[3])
    try:
        date(year, month, day)
    except ValueError:
        return None
    return _clip(year * 12 + month - 1, LOW_MONTH, PUBLIC_ANCHOR)


def _attribute(kind, value):
    if kind in {"AGE", "DUREE"}:
        suffix = r"ans?|années?" if kind == "AGE" else r"jours?|semaines?|mois|heures?"
        match = re.search(rf"(?<![\d.,-])(\d{{1,4}})\s*({suffix})\b", value, re.I)
        if match:
            span = 110 if kind == "AGE" else 365
            value = int(match[1])
            unit = match[2].lower()
            if unit.startswith("semaine"):
                value *= 7
            elif unit == "mois":
                value *= 30
            elif unit.startswith("heure"):
                value = (value + 12) // 24
            return kind, _clip(value, 0, span)
    if kind in {"DATE", "NAISSANCE"}:
        month = _date_month(value)
        if month is not None:
            return "DATE", month
    if kind == "CLASSE":
        match = re.search(r"(?<!\w)([2-6])(?:e|ème|eme|nde|de)?(?=[\sA-Z0-9_-]|$)|\b(1(?:re|ère|ere)|terminale|tle|seconde|première)\b", value, re.I)
        if match:
            if match[1]:
                return kind, 6 - int(match[1])
            token = match[2].lower()
            return kind, 6 if token in {"terminale", "tle"} else 4 if token == "seconde" else 5
    return None


def protect_attributes(items, directory, epsilon=1):
    eps = _eps(epsilon)
    parsed = [_attribute(kind, raw) for kind, raw in items]
    # Les types, le masque de parsing, le rang chronologique et le nombre de champs
    # sont publics dans la garantie conditionnelle. Limite de calcul publique.
    positions = [i for i, item in enumerate(parsed) if item is not None][:MAX_ATTRIBUTES]
    result = ["[MASQUÉ]"] * len(parsed)
    if not positions:
        return result
    _debit(directory, int(4 * eps))
    share = eps / len(positions)
    dates = []
    for i in positions:
        kind, value = parsed[i]
        if kind == "DATE":
            dates.append((value, i))
        elif kind == "CLASSE":
            result[i] = _ordinal(value, share)
        else:
            span, unit = (110, "ans") if kind == "AGE" else (365, "jours")
            result[i] = f"{_clip(_laplace(value, span, share), 0, span)} {unit}"
    previous = published = PUBLIC_ANCHOR
    for month, i in sorted(dates, key=lambda pair: (-pair[0], pair[1])):
        gap = _clip(_laplace(previous - month, DATE_SPAN, share), 0, DATE_SPAN)
        published = max(LOW_MONTH, published - gap)
        result[i] = f"{published % 12 + 1:02d}/{published // 12}"
        previous = month
    return result


def _grade(raw):
    if isinstance(raw, bool):
        raise PrivacyError("Une note doit être un nombre entre 0 et 20.")
    try:
        grade = Decimal(str(raw).replace(",", "."))
        if not grade.is_finite() or not 0 <= grade <= 20:
            raise ValueError
        return int((100 * grade).to_integral_value(rounding=ROUND_HALF_UP)), grade >= 10, min(3, int(grade // 5))
    except (ValueError, InvalidOperation, OverflowError) as exc:
        raise PrivacyError("Une note doit être un nombre entre 0 et 20.") from exc


def aggregate(rows, query, directory, epsilon=1):
    eps = _eps(epsilon)
    if query not in ("mean", "histogram", "pass_rate", "trend"):
        raise PrivacyError("Statistique inconnue.")
    if not isinstance(rows, (list, tuple)) or not 10 <= len(rows) <= 2000:
        raise PrivacyError("Un groupe public fixe de 10 à 2 000 élèves est requis.")
    if not all(isinstance(row, (list, tuple)) for row in rows):
        raise PrivacyError("Une ligne par élève est requise.")
    width = len(rows[0])
    if not (2 <= width <= 6 if query == "trend" else width == 1) or any(len(row) != width for row in rows):
        raise PrivacyError("Colonnes attendues : une par période, deux à six pour l’évolution.")
    grades = [[_grade(cell) for cell in row] for row in rows]
    n = len(grades)
    _debit(directory, int(4 * eps))
    if query == "pass_rate":
        count = sum(row[0][1] for row in grades)
        noisy = _clip(_laplace(count, 1, eps), 0, n)
        values, labels = [round(100 * noisy / n, 2)], ["Réussite (%)"]
    elif query == "histogram":
        counts = [0] * 4
        for row in grades:
            counts[row[0][2]] += 1
        values = [_clip(_laplace(count, 2, eps), 0, n) for count in counts]
        labels = ["[0, 5[", "[5, 10[", "[10, 15[", "[15, 20]"]
    else:
        labels = ["Moyenne /20"] if query == "mean" else [f"Période {p+1}" for p in range(width)]
        values = []
        for column in zip(*grades):
            ticks = sum(cell[0] for cell in column)
            noisy = _laplace(ticks, 2000 * width, eps)
            values.append(round(_clip(noisy, 0, 2000 * n) / (100 * n), 2))
    return {"query": query, "labels": labels, "values": values, "epsilon": float(eps)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialiser le registre de confidentialité de cette installation.")
    parser.add_argument("--init", required=True, metavar="DOSSIER")
    initialize_ledger(parser.parse_args().init)
