"""Parcours d'acceptation des sept exemples distribués, jusqu'aux octets du TXT."""
import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import app

EXAMPLES = Path(__file__).resolve().parents[1] / "corpus" / "exemples"
DOCUMENTS = ("bulletin.txt", "notes.csv", "notes.xlsx", "bulletin.docx",
             "bulletin.pdf", "bulletin-scan.pdf", "bulletin-scan.png")


@pytest.mark.parametrize("filename", DOCUMENTS)
def test_example_to_protected_download(filename):
    roster = (EXAMPLES / "liste-eleves.txt").read_text(encoding="utf-8").splitlines()
    with TestClient(app, base_url="http://localhost") as client:
        token = client.post("/api/session", json={}).json()["token"]
        client.headers.update({"X-Session": token})
        raw = (EXAMPLES / filename).read_bytes()
        reply = client.post("/api/import", json={
            "content": base64.b64encode(raw).decode(), "filename": filename,
            "roster": roster, "profile": "bulletins",
        })
        assert reply.status_code == 200, reply.text
        doc = reply.json()
        assert "Camille Brumelune" in doc["text"]
        preview = client.post("/api/preview", json={
            "document_id": doc["document_id"], "mode": "B", "reviewed": True,
            "entities": doc["entities"],
        }).json()
        download = client.post("/api/export", json={
            "confirmed": True, "validation_id": preview["validation_id"],
        })
        assert download.status_code == 200
        assert download.content == preview["text"].encode("utf-8")
        assert "Camille Brumelune" not in download.text and "ELEVE_" in download.text
        assert "15" in download.text
