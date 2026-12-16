"""Tests for PDF, DOCX, and TXT resume extraction."""
from __future__ import annotations

import io
import shutil
import zipfile
import zlib

import pytest
from docx import Document

from app import create_app
from resume_parser.extractor import (
    ScannedPdfError,
    UnsupportedFormatError,
    extract_text_from_bytes,
)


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


def _two_column_pdf() -> bytes:
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((50, 60), "JANE DOE", fontsize=16)
    page.insert_text((50, 90), "LeftOne", fontsize=11)
    page.insert_text((320, 90), "RightOne", fontsize=11)
    page.insert_text((50, 110), "LeftTwo", fontsize=11)
    page.insert_text((320, 110), "RightTwo", fontsize=11)
    return doc.tobytes()


def _image_only_pdf() -> bytes:
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    pixmap = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 800, 1000), False)
    pixmap.clear_with(255)
    page.insert_image(page.rect, pixmap=pixmap)
    return doc.tobytes()


def test_extract_pdf_two_column_reading_order():
    text = extract_text_from_bytes(_two_column_pdf(), "resume.pdf")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    assert lines[0] == "JANE DOE"
    # Column-major order: the whole left column precedes the right column.
    assert lines.index("LeftTwo") < lines.index("RightOne")


def test_extract_pdf_single_column_keeps_merged_lines():
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((50, 100), "Bachelor of Technology", fontsize=11)
    page.insert_text((300, 100), "Expected June 2026", fontsize=11)
    text = extract_text_from_bytes(doc.tobytes(), "resume.pdf")
    assert "Bachelor of Technology" in text
    assert "Expected June 2026" in text
    # Single-column pages keep legacy merged-line extraction.
    assert any("Bachelor of Technology" in line and "Expected June 2026" in line for line in text.splitlines())


def test_extract_pdf_image_only_raises_scanned_error():
    with pytest.raises(ScannedPdfError, match="scanned"):
        extract_text_from_bytes(_image_only_pdf(), "resume.pdf")


def test_extract_pdf_falls_back_to_ocr_when_embedded_text_missing(monkeypatch):
    import resume_parser.extractor as extractor

    monkeypatch.setattr(extractor, "_try_ocr_pdf", lambda data: "OCR extracted resume text")
    assert extract_text_from_bytes(_image_only_pdf(), "resume.pdf") == "OCR extracted resume text"


def test_try_ocr_pdf_returns_none_without_tesseract_or_text():
    import resume_parser.extractor as extractor

    # Blank image: either Tesseract is unavailable, or OCR finds no text.
    assert not extractor._try_ocr_pdf(_image_only_pdf())


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract not installed")
def test_ocr_extracts_text_from_rendered_image_pdf():
    pymupdf = pytest.importorskip("pymupdf")
    src = pymupdf.open()
    page = src.new_page(width=612, height=200)
    page.insert_text((40, 100), "QUICK BROWN FOX 12345", fontsize=24)
    pix = page.get_pixmap(dpi=200)
    doc = pymupdf.open()
    image_page = doc.new_page(width=612, height=792)
    image_page.insert_image(image_page.rect, pixmap=pix)

    text = extract_text_from_bytes(doc.tobytes(), "scanned.pdf")
    assert "QUICK" in text.upper()
    assert "12345" in text


def test_parse_endpoint_reports_scanned_pdf():
    client = create_app().test_client()
    res = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(_image_only_pdf()), "resume.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 400
    assert "scanned" in res.get_json()["error"].lower()


def test_extract_rejects_pdf_without_magic_bytes():
    with pytest.raises(UnsupportedFormatError, match="PDF"):
        extract_text_from_bytes(b"not a real pdf", "resume.pdf")


def test_extract_rejects_docx_without_document_xml():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "hi")
    with pytest.raises(UnsupportedFormatError, match="DOCX"):
        extract_text_from_bytes(buf.getvalue(), "resume.docx")


def test_extract_rejects_zip_bomb_docx():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", "A" * 25_000_000)
    with pytest.raises(UnsupportedFormatError, match="(?i)zip bomb|too large"):
        extract_text_from_bytes(buf.getvalue(), "resume.docx")


def test_extract_rejects_binary_txt():
    with pytest.raises(UnsupportedFormatError):
        extract_text_from_bytes(b"\x00\x01\x02binary\x00", "resume.txt")


def test_extract_txt_and_reject_unsupported():
    text = extract_text_from_bytes(b"Hello\nPython Developer", "cv.txt")
    assert "Python Developer" in text

    with pytest.raises(UnsupportedFormatError):
        extract_text_from_bytes(b"raw", "resume.rtf")
