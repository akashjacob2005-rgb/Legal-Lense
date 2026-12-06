"""Runtime settings, read from environment variables (and a .env file if present).

Plain dataclass instead of pydantic-settings so the core library has no web
dependencies and can be imported by tests, the CLI and the API alike.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader: KEY=VALUE lines, existing env vars win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    # LLM
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    temperature: float = 0.2

    # Ingestion
    max_upload_mb: int = 20
    max_pages: int = 200
    ocr_engines: list[str] = field(default_factory=lambda: ["tesseract", "doctr", "paddleocr"])
    # "best" = run every engine, keep the highest confidence; "first" = stop at the first usable result
    ocr_strategy: str = "best"
    ocr_min_chars_per_page: int = 40  # a page with less text than this is treated as scanned
    ocr_dpi: int = 300

    # NLP
    use_legalbert: bool = True
    legalbert_model: str = "nlpaueb/legal-bert-base-uncased"
    context_budget_chars: int = 120_000  # how much document text the agents receive

    # Storage / API
    database_path: Path = Path("data/legal_lense.db")
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:5173"])
    frontend_dist: Path | None = None

    # Accounts
    app_url: str = "http://localhost:5173"  # base of the password-reset link
    cookie_secure: bool = False  # set true when served over HTTPS
    # No email service is wired in, so reset links are written to the server log. With this on,
    # the link is also returned to the browser: handy locally, never enable it in production.
    auth_dev_reset_links: bool = False

    @classmethod
    def from_env(cls, env_file: str | Path | None = ".env") -> Settings:
        if env_file:
            _load_dotenv(Path(env_file))
        dist = os.getenv("FRONTEND_DIST")
        return cls(
            gemini_api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
            gemini_model=os.getenv("GEMINI_MODEL", cls.gemini_model),
            temperature=float(os.getenv("LLM_TEMPERATURE", cls.temperature)),
            max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", cls.max_upload_mb)),
            max_pages=int(os.getenv("MAX_PAGES", cls.max_pages)),
            ocr_engines=_list("OCR_ENGINES", "tesseract,doctr,paddleocr"),
            ocr_strategy=os.getenv("OCR_STRATEGY", cls.ocr_strategy),
            ocr_min_chars_per_page=int(os.getenv("OCR_MIN_CHARS_PER_PAGE", cls.ocr_min_chars_per_page)),
            ocr_dpi=int(os.getenv("OCR_DPI", cls.ocr_dpi)),
            use_legalbert=_bool("USE_LEGALBERT", True),
            legalbert_model=os.getenv("LEGALBERT_MODEL", cls.legalbert_model),
            context_budget_chars=int(os.getenv("CONTEXT_BUDGET_CHARS", cls.context_budget_chars)),
            database_path=Path(os.getenv("DATABASE_PATH", str(cls.database_path))),
            cors_origins=_list("CORS_ORIGINS", "http://localhost:5173"),
            frontend_dist=Path(dist) if dist else None,
            app_url=os.getenv("APP_URL", cls.app_url).rstrip("/"),
            cookie_secure=_bool("COOKIE_SECURE", False),
            auth_dev_reset_links=_bool("AUTH_DEV_RESET_LINKS", False),
        )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024
