import pytest
from backend import detect as d

def test_roster_and_context():
    text = "🙂 Élève : Inès Fontelune, INE 000000000AA. Note : 15/20."
    spans = d.detect(text, ["Inès Fontelune"])
    assert [(s["type"], text[s["start"]:s["end"]]) for s in spans] == [
        ("ELEVE","Inès Fontelune"), ("INE","000000000AA")]
    assert "15/20" in d.transform(text, spans, "A", {})

def test_consistent_local_mapping():
    mapping = {}
    t = "Élève : Noor Fablebrise. Élève : Noor Fablebrise."
    protected = d.transform(t, d.detect(t), "B", mapping)
    assert protected.count("ELEVE_001") == 2
    assert d.restore(protected, mapping) == t
    assert d.restore(protected, {}) == protected
    assert d.transform("Noor Fablebrise", d.detect("Noor Fablebrise", ["Noor Fablebrise"]), "B", mapping) == "ELEVE_001"
    with pytest.raises(ValueError):
        d.transform("ELEVE_001", [], "B", mapping)

def test_manual_span_and_validation():
    t = "Élève inconnu Telombre. 8/10."
    spans = [{"start":14, "end":22, "type":"ELEVE"}]
    assert d.transform(t, spans, "A", {}) == "Élève inconnu [MASQUÉ]. 8/10."
    for edits in ([*spans, *spans], [dict(start=0,end=50,type="AGE")], [dict(start=False,end=4,type="AGE")], [dict(start=0,end=4,type="XYZ")]):
        with pytest.raises(ValueError):
            d.validate_spans(t, edits)

def test_rule_overlap_covers_whole_address():
    t = "3 rue Camille Valbrume. Parents séparés."
    assert d.transform(t, d.detect(t), "A", {}) == "[MASQUÉ]. [MASQUÉ]."
    assert d.requires_local(t, d.detect(t), "familles")
    assert d.requires_local("Fiche médicale.", [], "copies")
    assert d.requires_local("Document", [], "maximal")
    assert not d.requires_local("Note 15/20.", [], "copies")

def test_configured_missing_model_blocks(monkeypatch, tmp_path):
    monkeypatch.setenv("EDUPRIVACY_NER_MODEL", str(tmp_path / "absent"))
    with pytest.raises(ValueError, match="indisponible"):
        d.detect("Texte")

def test_no_accidental_note_detection():
    t = "Notes : 8/10, 15/20, 19,5/20. Mesures : 4 V puis 2 A."
    # Classe exige un chiffre/niveau de classe plausible et une lettre.
    assert "15/20" in d.transform(t, d.detect(t), "A", {})

def test_tabular_context_protects_unknown_names_without_roster():
    text = "Élève\tNote\n  qwur ti \t9/20\nQua Xoi\t3/20"
    found = d.detect(text)
    assert [(s["type"], text[s["start"]:s["end"]]) for s in found] == [
        ("ELEVE","qwur ti"), ("ELEVE","Qua Xoi")]
    assert d.detect("Mesures : 4 V puis 2 A.") == []

def test_consistency_for_unambiguous_name_and_role():
    t = "Camille Valbrume. Élève : Camille Valbrume."
    assert d.transform(t, d.detect(t), "B", {}) == "ELEVE_001. Élève : ELEVE_001."


def test_prior_generic_alias_survives_later_role_label():
    mapping = {}
    first = "Camille Valbrume."
    later = "Élève : Camille Valbrume."
    assert d.transform(first, d.detect(first), "B", mapping) == "PERSONNE_001."
    assert d.transform(later, d.detect(later), "B", mapping) == "Élève : PERSONNE_001."
    assert d.restore("PERSONNE_001", mapping) == "Camille Valbrume"
