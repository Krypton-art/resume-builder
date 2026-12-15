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


def test_build_docx_contact_and_project_links_are_hyperlinks():
    doc_data = sample_doc()
    doc_data["contact"].update({
        "linkedin": "https://linkedin.com/in/ada",
        "github": "https://github.com/ada",
    })
    doc_data["projects"] = [{
        "id": "p1",
        "name": "Engine",
        "link": "https://github.com/ada/engine",
        "bullets": ["Built it."],
    }]

    reopened = Document(io.BytesIO(build_docx(doc_data)))
    targets = {
        rel.target_ref
        for rel in reopened.part.rels.values()
        if rel.reltype.endswith("hyperlink")
    }
    assert {
        "mailto:ada@example.com",
        "https://linkedin.com/in/ada",
        "https://github.com/ada",
        "https://example.com",
        "https://github.com/ada/engine",
    } <= targets

    with zipfile.ZipFile(io.BytesIO(build_docx(doc_data))) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "https://github.com/ada/engine" in xml


def test_build_docx_drops_unsafe_link_schemes():
    doc_data = sample_doc()
    doc_data["contact"]["website"] = "javascript:alert(1)"
    reopened = Document(io.BytesIO(build_docx(doc_data)))
    targets = {
        rel.target_ref
        for rel in reopened.part.rels.values()
        if rel.reltype.endswith("hyperlink")
    }
    assert not any(target.startswith("javascript:") for target in targets)


def test_build_docx_modern_template_styles_headings():
    with zipfile.ZipFile(io.BytesIO(build_docx(sample_doc(), template="modern"))) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "Calibri" in xml
    assert "1D5FD8" in xml


def test_build_docx_unknown_template_falls_back_to_classic():
    with zipfile.ZipFile(io.BytesIO(build_docx(sample_doc(), template="shiny"))) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "1D5FD8" not in xml


def test_build_docx_classic_template_matches_preview_styling():
    doc_data = sample_doc()
    doc_data["experience"][0].update({"start": "2020", "end": "2024"})
    with zipfile.ZipFile(io.BytesIO(build_docx(doc_data))) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    # Teal section headings like the on-screen paper.
    assert "0F766E" in xml
    # Experience dates pushed to the right margin with a tab stop.
    assert 'w:val="right"' in xml


def test_export_filename_fallback_and_whitelist():
    assert export_filename("") == "Resume.docx"
    assert export_filename("Ada/LOVELACE<script>") == "AdaLOVELACEscript.docx"
