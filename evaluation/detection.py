"""Depuis la racine : python -m evaluation.detection [--json fichier.json]."""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import tempfile
import time
import tracemalloc

from backend import detect, privacy

ROOT = Path(__file__).resolve().parents[1]
ANNOTATION = re.compile(r"\[\[([A-Z]+)\|([^\]]+)\]\]")

def unpack(item):
    text, spans, previous = "", [], 0
    for m in ANNOTATION.finditer(item["texte"]):
        text += item["texte"][previous:m.start()]
        spans.append((len(text), len(text) + len(m[2]), m[1]))
        text += m[2]
        previous = m.end()
    return text + item["texte"][previous:], spans

def render_c(text, found, state):
    values = [(s["type"], text[s["start"]:s["end"]]) for s in found]
    replacement = privacy.protect_attributes(values, state)
    out = text
    for s, value in reversed(list(zip(found, replacement))):
        out = out[:s["start"]] + value + out[s["end"]:]
    return out

def evaluate():
    items = json.loads((ROOT / "corpus" / "annote.json").read_text())
    per_type = collections.defaultdict(collections.Counter)
    summary = collections.defaultdict(collections.Counter)
    details = []
    elapsed = 0
    tracemalloc.start()
    for item in items:
        text, gold = unpack(item)
        start = time.perf_counter()
        found = detect.detect(text, item.get("liste"))
        elapsed += time.perf_counter() - start
        proposed = {(s["start"],s["end"],s["type"]) for s in found}
        for span in gold:
            per_type[span[2]]["attendu"] += 1
            if span in proposed:
                per_type[span[2]]["exact"] += 1
        for span in proposed:
            per_type[span[2]]["proposé"] += 1
        with tempfile.TemporaryDirectory() as state:
            # Simulation indépendante par dossier fictif pour empêcher le protocole
            # expérimental de modifier ou réinitialiser le registre de l'utilisateur.
            privacy.initialize_ledger(state)
            versions = {
                "Original": text,
                "A": detect.transform(text, found, "A", {}),
                "B": detect.transform(text, found, "B", {}),
                "C": render_c(text, found, state),
            }
        doc_report = {}
        for mode, value in versions.items():
            hits = sum(text[a:b].casefold() in value.casefold() for a,b,_ in gold)
            utility = sum(fragment in value for fragment in item["utilite"])
            summary[mode].update(résidus=hits, documents_avec_résidu=int(hits>0),
                                 utilité_conservée=utility, utilité_totale=len(item["utilite"]))
            doc_report[mode] = {"résidus":hits, "utilité_conservée":utility}
        details.append({"id":item["id"], "modes":doc_report})
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    tp = sum(v["exact"] for v in per_type.values())
    pred = sum(v["proposé"] for v in per_type.values())
    gold = sum(v["attendu"] for v in per_type.values())
    return {
        "ner_activé": bool(os.getenv("EDUPRIVACY_NER_MODEL")), "documents": len(items),
        "annotées":gold, "proposées":pred, "exactes":tp,
        "précision":round(tp/pred, 4), "rappel":round(tp/gold, 4),
        "F1":round(2*tp/(pred+gold), 4), "détection_secondes":round(elapsed, 4),
        "pic_tracemalloc_mio":round(peak/2**20, 2), "catégories":per_type,
        "comparaison":summary,"détails":details,
    }

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--json", type=Path)
    target = cli.parse_args().json
    output = json.dumps(evaluate(), indent=2, ensure_ascii=False) + "\n"
    if target:
        target.write_text(output, encoding="utf-8")
    else:
        print(output)
