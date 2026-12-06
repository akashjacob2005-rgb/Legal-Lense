"""FastAPI application.

    GET    /api/health                service status, model, OCR engines, tagger
    /api/auth/...                     accounts: register, login, logout, me, password reset (see auth.py)
    POST   /api/analyze               upload a document (multipart field "document"); ?refresh=true skips the cache
    GET    /api/documents             your past analyses, newest first
    GET    /api/documents/{id}        one of your stored reports
    DELETE /api/documents/{id}        delete one of your reports

Everything except /api/health and /api/auth needs a signed-in user, and each user
sees only their own reports.

If FRONTEND_DIST points at the built React app, it is served from "/" too, so the
whole product runs as one container on one origin.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .agents import LLMUnavailableError
from .auth import User, UserStore, build_auth
from .config import Settings
from .factory import build_pipeline
from .ingestion import UnsupportedFileError
from .ingestion.extract import TooManyPagesError
from .ingestion.ocr.ensemble import NoOcrEngineError
from .pipeline import EmptyDocumentError, Pipeline
from .schemas import AnalysisResult, DocumentSummary

log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, pipeline: Pipeline | None = None,
               users: UserStore | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(title="Legal Lense API", version=__version__)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                       allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"])

    state: dict[str, Pipeline] = {}

    def get_pipeline() -> Pipeline:
        if pipeline is not None:
            return pipeline
        if "p" not in state:
            try:
                state["p"] = build_pipeline(settings)
            except LLMUnavailableError as exc:
                raise HTTPException(503, str(exc)) from exc
        return state["p"]

    def give_old_reports_to(user: User) -> None:
        # The first account inherits reports saved before accounts existed.
        try:
            store = get_pipeline().store
        except HTTPException:
            return
        if store and (n := store.claim_unowned(user.id)):
            log.info("Assigned %d earlier report(s) to %s", n, user.username)

    auth_router, current_user = build_auth(settings, users or UserStore(settings.database_path),
                                           on_first_user=give_old_reports_to)
    app.include_router(auth_router)

    @app.get("/api/health")
    def health() -> dict:
        p = pipeline or state.get("p")
        return {
            "status": "ok",
            "version": __version__,
            "model": settings.gemini_model,
            "llm_configured": bool(settings.gemini_api_key) or pipeline is not None,
            "ocr_engines": p.ocr.names if p else None,
            "tagger": p.tagger.method if p else None,
        }

    @app.post("/api/analyze", response_model=AnalysisResult)
    def analyze(document: UploadFile = File(...), refresh: bool = Query(False),
                user: User = Depends(current_user)) -> AnalysisResult:
        # A plain `def` endpoint runs in FastAPI's thread pool, so a slow analysis
        # does not block other requests on the event loop.
        data = document.file.read(settings.max_upload_bytes + 1)
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(413, f"File is larger than {settings.max_upload_mb} MB.")
        try:
            return get_pipeline().analyze(data, document.filename or "document", use_cache=not refresh,
                                          user_id=user.id)
        except (UnsupportedFileError, TooManyPagesError) as exc:
            raise HTTPException(400, str(exc)) from exc
        except (EmptyDocumentError, NoOcrEngineError) as exc:
            raise HTTPException(422, str(exc)) from exc
        except LLMUnavailableError as exc:
            log.error("LLM failure: %s", exc)
            raise HTTPException(502, "The AI service is unavailable right now. Please try again.") from exc

    @app.get("/api/documents", response_model=list[DocumentSummary])
    def list_documents(limit: int = Query(50, ge=1, le=200),
                       user: User = Depends(current_user)) -> list[DocumentSummary]:
        store = get_pipeline().store
        return store.list(limit, user.id) if store else []

    @app.get("/api/documents/{doc_id}", response_model=AnalysisResult)
    def get_document(doc_id: str, user: User = Depends(current_user)) -> AnalysisResult:
        store = get_pipeline().store
        result = store.get(doc_id, user.id) if store else None
        if result is None:
            raise HTTPException(404, "Document not found.")
        return result

    @app.delete("/api/documents/{doc_id}", status_code=204)
    def delete_document(doc_id: str, user: User = Depends(current_user)) -> None:
        store = get_pipeline().store
        if not (store and store.delete(doc_id, user.id)):
            raise HTTPException(404, "Document not found.")

    dist = settings.frontend_dist
    if dist and Path(dist).is_dir():
        app.mount("/assets", StaticFiles(directory=Path(dist) / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            file = Path(dist) / path
            return FileResponse(file if path and file.is_file() else Path(dist) / "index.html")

    return app
# Run with: uvicorn legal_lense.api:create_app --factory
