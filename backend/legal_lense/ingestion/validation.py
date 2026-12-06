"""Decide what an upload really is from its bytes, not from its name.

A file called contract.pdf that is actually an executable must be rejected, so
the extension is only accepted when the content's magic bytes agree with it.
"""

from __future__ import annotations

import zipfile
from io import BytesIO
from pathlib import PurePath


class UnsupportedFileError(ValueError):
    """The upload is not a PDF, DOCX, TXT or image we can read."""


SUPPORTED = {".pdf": "pdf", ".docx": "docx", ".txt": "txt", ".png": "image", ".jpg": "image", ".jpeg": "image"}


def detect_kind(data: bytes, filename: str) -> str:
    """Return one of "pdf", "docx", "txt", "image"; raise UnsupportedFileError otherwise."""
    if not data:
        raise UnsupportedFileError("The file is empty.")

    ext = PurePath(filename or "").suffix.lower()
    claimed = SUPPORTED.get(ext)
    if claimed is None:
        raise UnsupportedFileError(f"Unsupported file type '{ext or 'none'}'. Upload PDF, DOCX, TXT, PNG or JPG.")

    if claimed == "pdf" and data[:5] == b"%PDF-":
        return "pdf"
    if claimed == "docx" and data[:2] == b"PK" and _is_docx(data):
        return "docx"
    if claimed == "image" and (data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff"):
        return "image"
    if claimed == "txt" and _looks_like_text(data):
        return "txt"

    raise UnsupportedFileError(f"The file content does not match its '{ext}' extension.")


def _is_docx(data: bytes) -> bool:
    try:
        with zipfile.ZipFile(BytesIO(data)) as zf:
            return "word/document.xml" in zf.namelist()
    except zipfile.BadZipFile:
        return False


def _looks_like_text(data: bytes) -> bool:
    sample = data[:4096]
    if b"\x00" in sample:
        return False
    try:
        sample.decode("utf-8")
    except UnicodeDecodeError:
        # A multi-byte character may be cut at the sample boundary; try latin-1 as a fallback.
        try:
            sample.decode("latin-1")
        except UnicodeDecodeError:
            return False
    return True
