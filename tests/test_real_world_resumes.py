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
            "education": {
                "degree": "Bachelor of Science in Computer Science",
                "institution": "University of Texas at Austin",
                "year": "2018",
                "gpa": None,
            },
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
            "education": {
                "degree": "Master of Technology in Information Systems",
                "institution": "National Institute of Technology",
                "year": "2017",
                "gpa": "8.4/10.0",
            },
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
            "education": {
                "degree": "Bachelor of Arts in Design",
                "institution": "School of Visual Arts",
                "year": "2016",
                "gpa": None,
            },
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
                "degree": "Bachelor of Technology in Computer Science",
                "institution": "Institute of Technical Education and Research (ITER)",
                "year": "2020",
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
            "education": {
                "degree": "Master of Science in Computer Science",
                "institution": "University of Munich",
                "year": "2019",
                "gpa": "1.7/2.0",
            },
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
    assert len(parsed["education"]) == 1, parsed["education"]
    entry = parsed["education"][0]
    assert entry["degree"] == wanted["degree"]
    assert entry["institution"] == wanted["institution"]
    assert entry["year"] == wanted["year"]
    assert entry["gpa"] == wanted["gpa"]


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
