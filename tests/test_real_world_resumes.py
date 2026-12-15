"""Regression checks against realistic resume layouts from the upload API."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest
from docx import Document

from app import create_app
from resume_parser.nlp_pipeline import parse_resume

FIXTURES = Path(__file__).parent / "fixtures" / "real_world"

CASES = [
    (
        "classic_backend.txt",
        {
            "contact": {
                "name": "MARCUS REED",
                "location": "Austin, TX",
                "phone": "(512) 555-0148",
                "email": "marcus.reed@example.com",
                "linkedin": "linkedin.com/in/marcusreed",
                "github": "github.com/marcusreed",
            },
            "education": {"institution": "University of Texas at Austin", "gpa": None},
        },
    ),
    (
        "compact_header.txt",
        {
            "contact": {
                "name": "Priya Nair",
                "location": "Bengaluru, India",
                "phone": "+91 98450 11223",
                "email": "priya.nair@example.com",
                "linkedin": None,
                "github": "https://github.com/priyanair",
            },
            "education": {"institution": "National Institute of Technology", "gpa": "8.4/10.0"},
        },
    ),
    (
        "role_first.txt",
        {
            "contact": {
                "name": "Elena Vasquez",
                "location": "Austin, TX",
                "phone": "+1 512 555 0188",
                "email": "elena.vasquez@example.com",
                "linkedin": "linkedin.com/in/elenavasquez",
                "github": None,
            },
            "education": {"institution": "School of Visual Arts", "gpa": None},
        },
    ),
    (
        "pdf_glyph_header.txt",
        {
            "contact": {
                "name": "ARJUN MEHTA",
                "location": "Pune, Maharashtra",
                "phone": " +91 90000 12345",
                "email": "arjun.mehta@example.com",
                "linkedin": None,
                "github": "https://github.com/Krypton-art",
            },
            "education": {
                "institution": "Institute of Technical Education and Research",
                "gpa": "7.7/10.0",
            },
        },
    ),
    (
        "unicode_international.txt",
        {
            "contact": {
                "name": "Renée Müller",
                "location": "München, Germany",
                "phone": "+49 89 12345678",
                "email": "renee.mueller@example.com",
                "linkedin": None,
                "github": "https://github.com/renee-codes",
            },
            "education": {"institution": "University of Munich", "gpa": "1.7/2.0"},
        },
    ),
]


@pytest.fixture(scope="module")
def client():
    return create_app().test_client()


def _assert_expected(parsed: dict, expected: dict) -> None:
    contact = parsed["contact"]
    for key, value in expected["contact"].items():
        assert contact[key] == value, f"contact.{key}"

    wanted = expected["education"]
    assert any(
        wanted["institution"] in (entry["institution"] or "")
        and entry["gpa"] == wanted["gpa"]
        for entry in parsed["education"]
    ), f"education entry for {wanted['institution']!r}: {parsed['education']}"


@pytest.mark.parametrize(("filename", "expected"), CASES)
def test_parser_handles_real_world_layout(filename: str, expected: dict) -> None:
    text = (FIXTURES / filename).read_text(encoding="utf-8")
    _assert_expected(parse_resume(text), expected)


@pytest.mark.parametrize(("filename", "expected"), CASES)
def test_upload_api_handles_real_world_txt_and_docx(client, filename: str, expected: dict) -> None:
    text = (FIXTURES / filename).read_text(encoding="utf-8")

    txt_response = client.post(
        "/api/parse",
        data={"file": (BytesIO(text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )
    assert txt_response.status_code == 200
    _assert_expected(txt_response.get_json()["parsed"], expected)

    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    docx_bytes = BytesIO()
    document.save(docx_bytes)

    docx_response = client.post(
        "/api/parse",
        data={"file": (BytesIO(docx_bytes.getvalue()), filename.replace(".txt", ".docx"))},
        content_type="multipart/form-data",
    )
    assert docx_response.status_code == 200
    _assert_expected(docx_response.get_json()["parsed"], expected)
