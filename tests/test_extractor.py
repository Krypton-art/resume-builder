"""Tests for PDF, DOCX, and TXT resume extraction."""
from __future__ import annotations

import io
import zlib

import pytest
from docx import Document

from resume_parser.extractor import UnsupportedFormatError, extract_text_from_bytes


def _build_minimal_pdf(text: str) -> bytes:
    """Construct a minimal valid single-page PDF containing the given ASCII text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream_data = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    compressed = zlib.compress(stream_data)

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        (
            f"4 0 obj << /Length {len(compressed)} /Filter /FlateDecode >>\nstream\n".encode("latin-1")
            + compressed
            + b"\nendstream endobj\n"
        ),
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(out)


def test_extract_docx_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("Priya Verma")
    doc.add_paragraph("Skills: Python, Flask, scikit-learn")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Education"
    table.cell(0, 1).text = "M.S. in Data Science"

    buf = io.BytesIO()
    doc.save(buf)

    text = extract_text_from_bytes(buf.getvalue(), "candidate.docx")
    assert "Priya Verma" in text
    assert "scikit-learn" in text
    assert "M.S. in Data Science" in text


def test_extract_pdf_bytes():
    pdf_bytes = _build_minimal_pdf("Aarav Sharma Python Flask Machine Learning")
    text = extract_text_from_bytes(pdf_bytes, "resume.pdf")
    assert "Aarav Sharma" in text
    assert "Machine Learning" in text


def test_extract_txt_and_reject_unsupported():
    text = extract_text_from_bytes(b"Hello\nPython Developer", "cv.txt")
    assert "Python Developer" in text

    with pytest.raises(UnsupportedFormatError):
        extract_text_from_bytes(b"raw", "resume.rtf")
