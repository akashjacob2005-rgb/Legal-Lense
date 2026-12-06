"""SQLite persistence for analysed documents.

Each result is stored with the SHA-256 of the uploaded bytes, so uploading the
same file twice returns the saved report instantly instead of paying for four
more LLM calls. Only the report and metadata are stored, never the file itself.

Every report belongs to a user (``user_id``); the cache and all lookups are scoped
to that user, so one account never sees another's reports. Reports made from the
command line have ``user_id = ''`` and are handed to the first account created.
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .schemas import AnalysisResult, DocumentSummary

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id            TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL DEFAULT '',
    sha256        TEXT NOT NULL,
    model         TEXT NOT NULL,
    filename      TEXT NOT NULL,
    title         TEXT NOT NULL,
    risk_score    INTEGER NOT NULL,
    risk_band     TEXT NOT NULL,
    pages         INTEGER NOT NULL,
    ocr_pages     INTEGER NOT NULL,
    runtime_ms    INTEGER NOT NULL,
    created_at    TEXT NOT NULL,
    result_json   TEXT NOT NULL,
    UNIQUE (user_id, sha256, model)
);
CREATE INDEX IF NOT EXISTS idx_documents_user_created ON documents (user_id, created_at DESC);
"""

# Databases from before accounts existed have no user_id column and a UNIQUE (sha256, model)
# constraint. SQLite cannot change a constraint in place, so the table is rebuilt once.
MIGRATE_ADD_USER = """
ALTER TABLE documents RENAME TO documents_old;
DROP INDEX IF EXISTS idx_documents_created;
""" + SCHEMA + """
INSERT INTO documents (id, user_id, sha256, model, filename, title, risk_score, risk_band, pages,
                       ocr_pages, runtime_ms, created_at, result_json)
SELECT id, '', sha256, model, filename, title, risk_score, risk_band, pages,
       ocr_pages, runtime_ms, created_at, result_json FROM documents_old;
DROP TABLE documents_old;
"""


class DocumentStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._tx() as cur:
            cur.execute("PRAGMA journal_mode=WAL")
            columns = {r["name"] for r in cur.execute("PRAGMA table_info(documents)")}
            cur.executescript(MIGRATE_ADD_USER if columns and "user_id" not in columns else SCHEMA)

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Cursor]:
        with self._lock:
            cur = self._conn.cursor()
            try:
                yield cur
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
            finally:
                cur.close()

    def find_by_hash(self, sha256: str, model: str, user_id: str = "") -> AnalysisResult | None:
        with self._tx() as cur:
            row = cur.execute("SELECT result_json FROM documents WHERE user_id = ? AND sha256 = ? AND model = ?",
                              (user_id, sha256, model)).fetchone()
        return AnalysisResult.model_validate_json(row["result_json"]) if row else None

    def save(self, result: AnalysisResult, user_id: str = "") -> None:
        d = result.diagnostics
        with self._tx() as cur:
            cur.execute(
                """INSERT OR REPLACE INTO documents
                   (id, user_id, sha256, model, filename, title, risk_score, risk_band, pages, ocr_pages,
                    runtime_ms, created_at, result_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (result.id, user_id, result.sha256, d.model, result.filename, result.report.title, result.risk_score,
                 result.risk_band, len(d.pages), d.ocr_pages, d.timings_ms.get("total", 0), result.created_at,
                 result.model_dump_json()),
            )

    def get(self, doc_id: str, user_id: str = "") -> AnalysisResult | None:
        with self._tx() as cur:
            row = cur.execute("SELECT result_json FROM documents WHERE id = ? AND user_id = ?",
                              (doc_id, user_id)).fetchone()
        return AnalysisResult.model_validate_json(row["result_json"]) if row else None

    def list(self, limit: int = 50, user_id: str = "") -> list[DocumentSummary]:
        with self._tx() as cur:
            rows = cur.execute(
                "SELECT id, filename, created_at, risk_score, risk_band, title FROM documents "
                "WHERE user_id = ? ORDER BY created_at DESC LIMIT ?", (user_id, limit)).fetchall()
        return [DocumentSummary(**dict(r)) for r in rows]

    def delete(self, doc_id: str, user_id: str = "") -> bool:
        with self._tx() as cur:
            cur.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, user_id))
            return cur.rowcount > 0

    def claim_unowned(self, user_id: str) -> int:
        """Give reports made before accounts existed (or from the CLI) to ``user_id``."""
        with self._tx() as cur:
            cur.execute("UPDATE OR IGNORE documents SET user_id = ? WHERE user_id = ''", (user_id,))
            return cur.rowcount

    def close(self) -> None:
        self._conn.close()
