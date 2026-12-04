"""Serveur monoposte EduPrivacy. Une instance et un worker par installation."""
import asyncio
import base64
import binascii
import os
import re
import secrets
import threading
import time
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers

from . import detect, extract, local_llm, privacy

MAX_BODY = 12 * 1024 * 1024
MAX_TEXT = 150_000
TTL = 30 * 60


@dataclass
class Session:
    touched: float = field(default_factory=time.monotonic)
    text: str = ""
    restricted: bool = True
    profile: str = ""
    document_id: str | None = None
    validation_id: str | None = None
    mapping: dict = field(default_factory=dict)
    output: str | None = None
    lock: threading.RLock = field(default_factory=threading.RLock)
    c_key: tuple | None = None
    c_output: str | None = None

    def forget_document(self):
        self.text = ""
        self.document_id = self.validation_id = None
        self.output = self.c_key = self.c_output = None
        self.restricted = True


sessions = {}
registry_lock = threading.Lock()
extractor_slot = threading.BoundedSemaphore(1)


def prune():
    now = time.monotonic()
    with registry_lock:
        expired = [key for key, s in sessions.items() if now - s.touched > TTL]
        for key in expired:
            del sessions[key]


async def expire_sessions():
    while True:
        await asyncio.sleep(60)
        prune()


@asynccontextmanager
async def lifespan(_app):
    task = asyncio.create_task(expire_sessions())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        with registry_lock:
            sessions.clear()


app = FastAPI(title="EduPrivacy", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


def error(message, status=400):
    raise HTTPException(status, detail=message)


class LocalBoundary:
    """Contrôle d'origine avant le routage, limite le corps même sans Content-Length."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        host = headers.get("host", "")
        origin = headers.get("origin")
        reject = None
        if not re.fullmatch(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?", host):
            reject = (403, "Hôte local requis.")
        elif origin and origin != f"{scope['scheme']}://{host}":
            reject = (403, "Origine de la requête refusée.")
        elif headers.get("sec-fetch-site") == "cross-site":
            reject = (403, "Requête intersite refusée.")
        elif scope["method"] == "POST" and headers.get("content-type", "").split(";")[0].strip() != "application/json":
            reject = (415, "Envoyez un objet JSON.")
        if reject:
            return await JSONResponse({"detail": reject[1]}, status_code=reject[0])(scope, receive, send)
        if scope["method"] == "POST":
            body = bytearray()
            while True:
                event = await receive()
                if event["type"] == "http.disconnect":
                    return
                body.extend(event.get("body", b""))
                if len(body) > MAX_BODY:
                    return await JSONResponse({"detail": "Fichier trop volumineux."}, status_code=413)(scope, receive, send)
                if not event.get("more_body"):
                    break
            original_receive = receive
            replay = bytes(body)
            del body

            async def receive():
                nonlocal replay
                if replay is not None:
                    data, replay = replay, None
                    return {"type": "http.request", "body": data}
                return await original_receive()

        async def secured(event):
            if event["type"] == "http.response.start":
                event["headers"].extend([
                    (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"), (b"referrer-policy", b"no-referrer"),
                    (b"content-security-policy", b"default-src 'self'; connect-src 'self'; script-src 'self'; "
                     b"style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; object-src 'none'; "
                     b"frame-ancestors 'none'; base-uri 'none'; form-action 'none'")])
            await send(event)
        return await self.app(scope, receive, secured)


app.add_middleware(LocalBoundary)


@app.exception_handler(RequestValidationError)
async def invalid(_request, _exc):
    return JSONResponse({"detail": "Format de requête invalide."}, status_code=422)


@app.exception_handler(Exception)
async def internal(_request, _exc):
    return JSONResponse({"detail": "Traitement interrompu. Aucune sortie validée."}, status_code=500)


def current(request: Request):
    key = request.headers.get("x-session", "")
    with registry_lock:
        s = sessions.get(key)
        if s is None or time.monotonic() - s.touched > TTL:
            sessions.pop(key, None)
            error("Session expirée. Redémarrez une session.", 401)
        s.touched = time.monotonic()
        return s


def config():
    return {"local_export": os.getenv("EDUPRIVACY_LOCAL_EXPORT", "1") == "1",
            "llm_enabled": local_llm.enabled(), "stats_enabled": os.getenv("EDUPRIVACY_STATS", "1") == "1"}


def state_dir():
    return Path(os.getenv("EDU_PRIVACY_STATE", "~/.local/state/eduprivacy")).expanduser()


@app.post("/api/session")
def new_session():
    prune()
    with registry_lock:
        if len(sessions) >= 32:
            error("Trop de sessions ouvertes.", 429)
        key = secrets.token_urlsafe(32)
        sessions[key] = Session()
    return {"token": key}


@app.delete("/api/session", status_code=204)
def close(request: Request, s=Depends(current)):
    with s.lock, registry_lock:
        sessions.pop(request.headers["x-session"], None)
        s.forget_document()
        s.mapping.clear()
    return Response(status_code=204)


@app.get("/api/config")
def settings(s=Depends(current)):
    return config()


@app.post("/api/import")
def ingest(data: dict = Body(...), s=Depends(current)):
    with s.lock:
        s.forget_document()
        if ("text" in data) == ("content" in data):
            error("Choisissez une seule source (texte ou fichier).")
        roster = data.get("roster") or []
        if not isinstance(roster, list) or len(roster) > 2000 or any(not isinstance(n, str) or len(n) > 160 for n in roster):
            error("Liste locale invalide.")
        profile = data.get("profile", next(iter(detect.PROFILES)))
        if not isinstance(profile, str) or profile not in detect.PROFILES:
            error("Profil de traitement inconnu.")
        if "content" in data:
            try:
                content = data["content"]
                if not isinstance(content, str) or not isinstance(data.get("filename"), str):
                    raise ValueError
                if not extractor_slot.acquire(blocking=False):
                    error("Une extraction est déjà en cours. Réessayez dans quelques instants.", 429)
                try:
                    text = extract.extract(data["filename"], base64.b64decode(content, validate=True))
                finally:
                    extractor_slot.release()
            except extract.ExtractionError as exc:
                error(str(exc))
            except (TypeError, ValueError, binascii.Error):
                error("Fichier illisible.")
        else:
            text = data["text"]
        if not isinstance(text, str):
            error("Texte invalide.")
        try:
            text = extract.checked(text)
        except extract.ExtractionError as exc:
            error(str(exc))
        try:
            spans = detect.detect(text, roster)
            sensitive = detect.requires_local(text, spans, profile)
        except (ValueError, RuntimeError):
            error("Analyse incomplète. Vérifiez la configuration du détecteur local.")
        s.profile, s.text, s.restricted = profile, text, sensitive
        s.document_id = secrets.token_urlsafe(24)
        return {"document_id": s.document_id, "text": text, "entities": spans, "restricted": sensitive, "mode": "D" if sensitive else "A",
                "warnings": ["Relisez le texte intégral et ajoutez les informations indirectement identifiantes."]}


@app.post("/api/preview")
def preview(data: dict = Body(...), s=Depends(current)):
    with s.lock:
        s.output = None
        s.validation_id = None
        if data.get("document_id") != s.document_id:
            error("Le document a changé. Recommencez sa validation.", 409)
        if not s.text or data.get("reviewed") is not True:
            error("Validez la relecture du document et des détections avant le traitement.")
        mode = data.get("mode")
        items = data.get("entities")
        if not isinstance(items, list) or len(items) > MAX_TEXT or any(not isinstance(i, dict) for i in items):
            error("Liste de détections invalide.")
        try:
            spans = detect.validate_spans(s.text, items)
        except (ValueError, TypeError, KeyError):
            error("Plages de détection invalides ou superposées.")
        s.restricted = s.restricted or detect.requires_local(s.text, spans, s.profile)
        if mode not in ("A", "B", "C", "D") or (s.restricted and mode != "D"):
            error("Ce document requiert le mode local D, ou le mode choisi est invalide.")
        if mode == "C":
            if data.get("published") is not True:
                error("Confirmez la publication des attributs perturbés et la dépense de budget.")
            epsilon = data.get("epsilon", 1)
            key = (epsilon,) + tuple((e["start"], e["end"], e["type"]) for e in spans)
            if s.c_key != key or s.c_output is None:
                items = [(e["type"], s.text[e["start"]:e["end"]]) for e in spans]
                try:
                    substitutions = privacy.protect_attributes(items, state_dir(), epsilon=epsilon)
                except privacy.PrivacyError as exc:
                    error(str(exc))
                pos, chunks = 0, []
                for ent, sub in zip(spans, substitutions, strict=True):
                    chunks.extend([s.text[pos:ent["start"]], sub])
                    pos = ent["end"]
                s.c_output = "".join(chunks) + s.text[pos:]
                s.c_key = key
            s.output = s.c_output
        else:
            try:
                s.output = detect.transform(s.text, spans, mode, s.mapping)
            except ValueError:
                error("Impossible de produire une sortie sûre avec ces détections.")
        s.validation_id = secrets.token_urlsafe(24)
        return {"text": s.output, "mode": mode, "validation_id": s.validation_id}


@app.post("/api/export")
def export(data: dict = Body(...), s=Depends(current)):
    with s.lock:
        if not config()["local_export"]:
            error("L’export local est désactivé par l’administrateur.", 403)
        if s.output is None:
            error("Aucun document validé à exporter.", 409)
        if data.get("confirmed") is not True or data.get("validation_id") != s.validation_id:
            error("Confirmez votre relecture de cette version avant de l’exporter.", 409)
        return PlainTextResponse(s.output, headers={"Content-Disposition": 'attachment; filename="document-protege.txt"'})


@app.post("/api/restore")
def restore(data: dict = Body(...), s=Depends(current)):
    with s.lock:
        text = data.get("text")
        if not isinstance(text, str) or len(text) > MAX_TEXT:
            error("Texte de restitution invalide.")
        return {"text": detect.restore(text, s.mapping)}


@app.post("/api/llm")
def verify(data: dict = Body(...), s=Depends(current)):
    with s.lock:
        if not s.text:
            error("Importez un document.")
        s.output = None
        try:
            suggestions = local_llm.suggest(s.text, data.get("url"), data.get("model"))
        except local_llm.LocalModelError as exc:
            error(str(exc))
        return {"suggestions": suggestions}


@app.post("/api/stats")
def stats(data: dict = Body(...), s=Depends(current)):
    if not config()["stats_enabled"]:
        error("Les statistiques protégées sont désactivées.", 403)
    if data.get("confirmed") is not True:
        error("Confirmez l’unicité des élèves et la dépense de budget.")
    try:
        return privacy.aggregate(data.get("rows"), data.get("query"), state_dir(), epsilon=data.get("epsilon", 1))
    except privacy.PrivacyError as exc:
        error(str(exc))


dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="interface")
