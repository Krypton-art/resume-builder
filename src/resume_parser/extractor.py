"""Extract plain text from PDF, DOCX, and TXT resume files."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from docx import Document
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class UnsupportedFormatError(ValueError):
    """Raised when an uploaded file has an unsupported extension."""


class ScannedPdfError(UnsupportedFormatError):
    """Raised when a PDF has no embedded text layer (scanned images)."""


_Line = tuple[float, float, float, float, str]


def _line_sort_key(line: _Line) -> tuple[float, float]:
    x0, y0, _x1, _y1, _text = line
    return (round(y0 / 2) * 2, x0)


def _find_gutter(lines: list[_Line], page_width: float) -> tuple[float, float] | None:
    """Find a vertical gutter separating two columns, if one exists.

    Requires sustained columns (several lines per side) and few lines crossing
    the gutter, so single-column pages with right-aligned dates stay intact.
    """
    left_lines = [line for line in lines if line[0] < page_width * 0.40]
    right_lines = [line for line in lines if line[0] >= page_width * 0.45]
    if len(left_lines) < 3 or len(right_lines) < 2:
        return None
    left_ends = [x1 for _x0, _y0, x1, _y1, _t in left_lines if x1 < page_width * 0.65]
    if not left_ends:
        return None
    gutter_left = max(left_ends)
    gutter_right = min(line[0] for line in right_lines)
    if gutter_right - gutter_left < 12:
        return None
    if not (page_width * 0.12 <= gutter_left and gutter_right <= page_width * 0.88):
        return None
    crossing = sum(1 for x0, _y0, x1, _y1, _t in lines if x0 < gutter_left and x1 > gutter_right)
    if crossing > max(1, int(0.2 * len(lines))):
        return None
    return gutter_left, gutter_right


def _order_lines(lines: list[_Line], page_width: float) -> tuple[list[_Line], bool]:
    """Order lines column-first when a two-column layout is detected.

    Returns the ordered lines and whether column ordering was applied.
    """
    gutter = _find_gutter(lines, page_width)
    if not gutter:
        return sorted(lines, key=_line_sort_key), False

    gutter_left, gutter_right = gutter
    spanning: list[_Line] = []
    left: list[_Line] = []
    right: list[_Line] = []
    for line in lines:
        x0, _y0, x1, _y1, _text = line
        if x1 <= gutter_right:
            left.append(line)
        elif x0 >= gutter_left:
            right.append(line)
        else:
            spanning.append(line)

    column_min_y = min((line[1] for line in left + right), default=0.0)
    spanning_before = sorted(
        (line for line in spanning if line[1] < column_min_y), key=_line_sort_key
    )
    spanning_after = sorted(
        (line for line in spanning if line[1] >= column_min_y), key=_line_sort_key
    )
    return (
        spanning_before
        + sorted(left, key=_line_sort_key)
        + sorted(right, key=_line_sort_key)
        + spanning_after,
        True,
    )


def _extract_with_pymupdf(data: bytes) -> tuple[str, bool] | None:
    """Extract text with PyMuPDF; second value flags any two-column page."""
    try:
        import pymupdf
    except ImportError:
        return None

    page_texts: list[str] = []
    any_columns = False
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            lines: list[_Line] = []
            for block in page.get_text("dict").get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    text = "".join(
                        span.get("text", "") for span in line.get("spans", [])
                    ).strip()
                    if text:
                        x0, y0, x1, y1 = line["bbox"]
                        lines.append((x0, y0, x1, y1, text))
            ordered, used_columns = _order_lines(lines, page.rect.width)
            any_columns = any_columns or used_columns
            page_texts.append("\n".join(text for *_bbox, text in ordered))
    return "\n".join(page_texts), any_columns


def _extract_with_pypdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


_MAX_DOCX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024
_MAX_DOCX_COMPRESSION_RATIO = 100


def _validate_pdf_magic(data: bytes) -> None:
    if not data.lstrip(b" \t\r\n").startswith(b"%PDF-"):
        raise UnsupportedFormatError(
            "File is not a valid PDF (missing %PDF header). Supported formats: PDF, DOCX, TXT."
        )


def _validate_docx(data: bytes) -> None:
    if not data.startswith(b"PK\x03\x04"):
        raise UnsupportedFormatError(
            "File is not a valid DOCX (expected a ZIP archive). Supported formats: PDF, DOCX, TXT."
        )
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
    except zipfile.BadZipFile as err:
        raise UnsupportedFormatError(
            "File is not a valid DOCX (corrupt ZIP archive). Supported formats: PDF, DOCX, TXT."
        ) from err
    if "word/document.xml" not in {info.filename for info in infos}:
        raise UnsupportedFormatError(
            "File is not a valid DOCX (missing word/document.xml). Supported formats: PDF, DOCX, TXT."
        )
    total_size = sum(info.file_size for info in infos)
    compressed_size = sum(info.compress_size for info in infos)
    if total_size > _MAX_DOCX_UNCOMPRESSED_BYTES or (
        compressed_size and total_size / compressed_size > _MAX_DOCX_COMPRESSION_RATIO
    ):
        raise UnsupportedFormatError(
            "DOCX appears to be a zip bomb or excessively large archive."
        )


def _try_ocr_pdf(data: bytes) -> str | None:
    """OCR scanned pages when Pillow, pytesseract, and Tesseract are available.

    Returns None when OCR is unavailable or finds no text, so callers can fall
    back to the scanned-PDF error. At most the first 10 pages are OCRed.
    """
    try:
        import shutil

        if not shutil.which("tesseract"):
            return None
        import pymupdf
        import pytesseract
        from PIL import Image
    except Exception:
        return None

    try:
        texts: list[str] = []
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            for page in list(doc)[:10]:
                pix = page.get_pixmap(dpi=200)
                image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                texts.append(pytesseract.image_to_string(image))
    except Exception:
        return None
    text = "\n".join(texts).strip()
    return text or None


def extract_text_from_pdf_bytes(data: bytes) -> str:
    """Extract text from raw PDF bytes.

    Multi-column pages use PyMuPDF's column-ordered lines; all other pages
    keep the legacy pypdf extraction, whose merged lines the parser's
    heuristics were validated against.
    """
    _validate_pdf_magic(data)
    candidate: tuple[str, bool] | None = None
    try:
        candidate = _extract_with_pymupdf(data)
    except Exception:
        candidate = None

    if candidate is not None and candidate[1] and candidate[0].strip():
        text = candidate[0]
    else:
        text = _extract_with_pypdf(data)
        if not text.strip() and candidate is not None:
            text = candidate[0]

    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not cleaned:
        ocr_text = _try_ocr_pdf(data)
        if ocr_text:
            cleaned = "\n".join(line.strip() for line in ocr_text.splitlines() if line.strip())
    if not cleaned:
        raise ScannedPdfError(
            "This PDF appears to be a scanned image with no embedded text and no readable OCR text. "
            "Install Tesseract to enable OCR, or upload a text-based PDF, DOCX, or TXT file instead."
        )
    return cleaned


def extract_text_from_docx_bytes(data: bytes) -> str:
    """Extract paragraph and table text from raw DOCX bytes."""
    _validate_docx(data)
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
    if b"\x00" in data[:8192]:
        raise UnsupportedFormatError(
            "File appears to be binary, not plain text. Supported formats: PDF, DOCX, TXT."
        )
    return data.decode("utf-8", errors="replace").strip()


def extract_text_from_file(path: str | Path) -> str:
    """Read a resume file from disk and extract its text."""
    file_path = Path(path)
    return extract_text_from_bytes(file_path.read_bytes(), file_path.name)
