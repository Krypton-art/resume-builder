"""Extract plain text from PDF, DOCX, and TXT resume files."""
from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class UnsupportedFormatError(ValueError):
    """Raised when an uploaded file has an unsupported extension."""


def extract_text_from_pdf_bytes(data: bytes) -> str:
    """Extract text from raw PDF bytes using pypdf."""
    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(line.strip() for line in "\n".join(pages).splitlines() if line.strip())


def extract_text_from_docx_bytes(data: bytes) -> str:
    """Extract paragraph and table text from raw DOCX bytes."""
    doc = Document(io.BytesIO(data))
    chunks: list[str] = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text and cell.text.strip())
            if row_text:
                chunks.append(row_text)
    return "\n".join(chunks)


def extract_text_from_bytes(data: bytes, filename: str) -> str:
    """Dispatch extraction based on filename extension."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFormatError(
            f"Unsupported file format '{ext or 'unknown'}'. Supported formats: PDF, DOCX, TXT."
        )
    if ext == ".pdf":
        return extract_text_from_pdf_bytes(data)
    if ext == ".docx":
        return extract_text_from_docx_bytes(data)
    return data.decode("utf-8", errors="replace").strip()


def extract_text_from_file(path: str | Path) -> str:
    """Read a resume file from disk and extract its text."""
    file_path = Path(path)
    return extract_text_from_bytes(file_path.read_bytes(), file_path.name)
