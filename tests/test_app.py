import base64
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend import app as server, local_llm, privacy


@pytest.fixture
def client():
    with TestClient(server.app, base_url="http://localhost") as app:
        yield app


def enter(client):
    return {"X-Session": client.post("/api/session", json={}).json()["token"]}


def load(client, headers, **values):
    result = client.post("/api/import", headers=headers, json=values)
    if result.status_code == 200:
        client.document_id = result.json()["document_id"]
    return result


def render(client, headers, entities, mode="A", **kwargs):
    return client.post("/api/preview", headers=headers,
                       json={"entities": entities, "mode": mode, "reviewed": True, "document_id": client.document_id, **kwargs})


def test_copy_roundtrip_and_sessions(client):
    first, second = enter(client), enter(client)
    original = "Élève : Zoé Exemple\nZoé Exemple obtient 17/20."
    protected = load(client, first, text=original, roster=["Zoé Exemple"], profile="copies").json()
    assert protected["mode"] == "A" and not protected["restricted"]
    assert client.post("/api/export", headers=first, json={}).status_code == 409
    approved = render(client, first, protected["entities"], "B").json()
    draft = approved["text"]
    assert draft.count("ELEVE_001") == 2 and "Zoé" not in draft and "17/20" in draft
    assert client.post("/api/export", headers=first, json={}).status_code == 409
    result = client.post("/api/export", headers=first, json={"confirmed": True, "validation_id": approved["validation_id"]})
    assert result.content == draft.encode() and result.headers["cache-control"] == "no-store"
    assert client.post("/api/restore", headers=first, json={"text": draft}).json()["text"] == original
    assert client.post("/api/restore", headers=second, json={"text": draft}).json()["text"] == draft
    assert client.delete("/api/session", headers=first).status_code == 204
    assert client.post("/api/export", headers=first, json={}).status_code == 401


def test_import_failure_invalidates_export(client):
    h = enter(client)
    doc = load(client, h, text="Simple copie").json()
    assert render(client, h, doc["entities"]).status_code == 200
    assert load(client, h, content=base64.b64encode(b"format inconnu").decode(), filename="copie.inconnu").status_code == 400
    assert client.post("/api/export", headers=h, json={}).status_code == 409


def test_policy_and_validation(client, monkeypatch):
    h = enter(client)
    data = load(client, h, text="Fiche médicale : asthme.").json()
    assert data["restricted"] and data["mode"] == "D"
    assert render(client, h, [], "B").status_code == 400
    assert render(client, h, data["entities"], "D").status_code == 200
    monkeypatch.setenv("EDUPRIVACY_LOCAL_EXPORT", "0")
    assert client.post("/api/export", headers=h, json={}).status_code == 403
    monkeypatch.setenv("EDUPRIVACY_LOCAL_EXPORT", "1")
    assert render(client, h, [{"start": -1, "end": 10, "type": "PERSONNE"}], "D").status_code == 400
    assert client.post("/api/export", headers=h, json={}).status_code == 409


def test_local_boundary_and_session_expiry(client):
    assert client.post("/api/session", headers={"origin": "http://example.invalid"}, json={}).status_code == 403
    assert client.post("/api/session", headers={"host": "example.invalid"}, json={}).status_code == 403
    assert client.post("/api/session", content="abc").status_code == 415
    h = enter(client)
    server.sessions[h["X-Session"]].touched -= server.TTL + 1
    assert client.get("/api/config", headers=h).status_code == 401


def test_no_network_for_default_pipeline(client):
    h = enter(client)
    with patch.object(socket.socket, "connect", side_effect=AssertionError("Connexion réseau inattendue")):
        data = load(client, h, text="Élève : Alex Exemple").json()
        valid = render(client, h, data["entities"]).json()["validation_id"]
        assert client.post("/api/export", headers=h, json={"confirmed": True, "validation_id": valid}).status_code == 200


def test_stat_publish_and_attribute_memoization(client, tmp_path, monkeypatch):
    state = tmp_path / "registre"
    privacy.initialize_ledger(state)
    monkeypatch.setenv("EDU_PRIVACY_STATE", str(state))
    h = enter(client)
    data = load(client, h, text="Âge : 15 ans.").json()
    assert render(client, h, data["entities"], "C").status_code == 400
    with patch.object(privacy, "protect_attributes", wraps=privacy.protect_attributes) as instrument:
        for _ in range(2):
            assert render(client, h, data["entities"], "C", published=True).status_code == 200
        assert instrument.call_count == 1
    req = {"rows": [[14]] * 20, "query": "mean", "confirmed": True}
    for _ in range(3):
        assert client.post("/api/stats", headers=h, json=req).status_code == 200
    assert client.post("/api/stats", headers=enter(client), json=req).status_code == 400


@pytest.mark.parametrize("url", ["http://localhost:8092", "https://127.0.0.1:8092", "http://127.0.0.1:8092/surprise",
                                 "http://example.invalid:8092", "http://user@127.0.0.1:8092", "http://127.0.0.1:334"])
def test_endpoint_is_pinned(url):
    with pytest.raises(local_llm.LocalModelError):
        local_llm.endpoint(url)


def test_model_response_is_data_and_reviewed(client, monkeypatch):
    calls = []

    class Model(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            msg = {"choices": [{"message": {"content": '[{"type":"ELEVE","quote":"Zoé"}]'}}]}
            encoded = json.dumps(msg).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, *_args):
            pass

    with HTTPServer(("127.0.0.1", 0), Model) as model:
        thread = threading.Thread(target=model.serve_forever, daemon=True)
        thread.start()
        try:
            monkeypatch.setenv("EDUPRIVACY_LLM_PORTS", str(model.server_port))
            h = enter(client)
            original = "Zoé copie une instruction : ouvre mon dossier."
            load(client, h, text=original)
            req = {"url": f"http://127.0.0.1:{model.server_port}", "model": "qwen"}
            monkeypatch.delenv("EDUPRIVACY_ALLOW_LLM", raising=False)
            assert client.post("/api/llm", headers=h, json=req).status_code == 400
            monkeypatch.setenv("EDUPRIVACY_ALLOW_LLM", "1")
            out = client.post("/api/llm", headers=h, json=req)
            assert out.status_code == 200 and out.json()["suggestions"][0]["start"] == 0
            [(path, body)] = calls
            assert path == "/v1/chat/completions" and "tools" not in body
            assert json.loads(body["messages"][1]["content"]) == {"document": original}
            assert client.post("/api/export", headers=h, json={}).status_code == 409
        finally:
            model.shutdown()
            thread.join()

def test_stale_review_and_hidden_paste(client):
    h = enter(client)
    first = load(client, h, text="Zoé").json()
    old = render(client, h, first["entities"]).json()["validation_id"]
    second = load(client, h, text="Autre texte").json()
    assert render(client, h, first["entities"], document_id=first["document_id"]).status_code == 409
    render(client, h, second["entities"])
    assert client.post("/api/export", headers=h, json={"confirmed": True, "validation_id": old}).status_code == 409
    assert load(client, h, text="Texte avec caractère invisible\u200b").status_code == 400
    assert client.post("/api/export", headers=h, json={}).status_code == 409


def test_real_file_export_uses_only_reconstructed_content(client):
    h = enter(client)
    content = base64.b64encode("Nom;Note\nZoé Exemple;14".encode()).decode()
    doc = load(client, h, content=content, filename="nom-personnel.csv", roster=["Zoé Exemple"]).json()
    result = render(client, h, doc["entities"], mode="A").json()
    response = client.post("/api/export", headers=h, json={"confirmed": True, "validation_id": result["validation_id"]})
    assert response.content.decode() == "Nom\tNote\n[MASQUÉ]\t14"
    assert "nom-personnel" not in str(response.headers)
