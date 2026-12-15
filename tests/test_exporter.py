"""DOCX exporter contract tests: RED phase."""
from __future__ import annotations

import io
import zipfile

import pytest
from docx import Document

from resume_builder.exporter import build_docx, export_filename


def sample_doc():
    return {
        "version": 1,
        "contact": {"name": "Ada Lovelace", "email": "ada@example.com", "website": "https://example.com"},
        "summary": "Engineer",
        "experience": [{"id": "e1", "role": "Engineer", "company": "Acme", "bullets": ["Built systems."]}],
        "education": [],
        "projects": [],
        "skills": [],
        "certifications": [],
    }


def test_build_docx_returns_reopenable_bytes():
    data = build_docx(sample_doc())
    assert data[:2] == b"PK"
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert zf.testzip() is None
    doc = Document(io.BytesIO(data))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "Ada Lovelace" in text
    assert "EXPERIENCE" in text


def test_export_filename_fallback_and_whitelist():
    assert export_filename("") == "Resume.docx"
    assert export_filename('Ada/LOVELACE<script>') == "Ada_LOVELACEscript.docx"
