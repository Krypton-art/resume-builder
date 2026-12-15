"""Tests for NLTK preprocessing, spaCy NER, and structured resume parsing."""
from __future__ import annotations

from resume_parser.nlp_pipeline import parse_resume, preprocess_text

SAMPLE_RESUME = """Ananya Sharma
Machine Learning Engineer | Bengaluru, India
Email: ananya.sharma@example.com | Phone: +1-555-312-8842
LinkedIn: linkedin.com/in/ananya-sharma-21 | GitHub: github.com/ananyasharma

SUMMARY
Machine learning engineer building NLP pipelines with Python, scikit-learn, NLTK, spaCy, and C++.

SKILLS
Python, Flask, scikit-learn, NLTK, spaCy, C++, Docker, PostgreSQL

EXPERIENCE
ML Engineer — NovaFin Analytics (2022 - Present)
- Built resume classifier with 5-fold cross-validation.
- Deployed Flask inference APIs in Docker.

Software Intern — Helios AI (2021 - 2022)
- Automated text preprocessing pipelines.

EDUCATION
M.S. in Data Science, Indian Institute of Technology Delhi (2021) | GPA: 3.88/4.0
"""


GLYPH_HEADER_RESUME = """ARUNKUMAR MENON
♂phone  +91 90000 12345 |✉ arunkumar.menon@example.com |/github Krypton-art |♂¶ap-¶arker Riverton, California

PROFESSIONAL SUMMARY
Machine Learning engineer building NLP pipelines with Python, scikit-learn, NLTK, and spaCy.

SKILLS
Machine Learning, Python, Flask

EDUCATION
Bachelor of Technology in Computer Science, ITER University (2026) | CGPA: 7.7/10.0
"""


REAL_WORLD_RESUME = """Priya Nathan
14 Oak Street, Austin, TX
 +91 90000 12345 | priya.nathan@example.com | github PriyaCodes

SUMMARY
Machine Learning engineer with five years of experience building APIs.

SKILLS
Python, Flask, scikit-learn

EDUCATION
Bachelor of Technology in Computer Science
Institute of Technology, CGPA: 7.7/10.0

EXPERIENCE
Software Engineer | Nova Systems (2021 - Present)
- Built REST APIs with Flask.
"""


COMPACT_HEADER_RESUME = """John Smith | Seattle, WA
john.smith@example.com | +1-555-312-8842 | github johnsmith

SUMMARY
Backend engineer building APIs.

SKILLS
Python, Flask
"""

NON_ASCII_RESUME = """Renée Müller
München, Germany
renee.mueller@example.com | +49 89 12345678

SUMMARY
Software engineer.

SKILLS
Python
"""

ROLE_FIRST_RESUME = """SOFTWARE ENGINEER
Jane Doe
Austin, TX
jane.doe@example.com

SUMMARY
Engineer building services.

SKILLS
Python
"""


def test_preprocess_strips_urls_emails_and_stopwords():
    cleaned = preprocess_text("Email test@example.com at https://example.com with Python and the Flask")
    assert "example.com" not in cleaned
    assert "python" in cleaned
    assert "flask" in cleaned
    assert "and" not in cleaned.split()


def test_parse_resume_extracts_contact_skills_education_experience_and_ner():
    parsed = parse_resume(SAMPLE_RESUME)

    contact = parsed["contact"]
    assert contact["email"] == "ananya.sharma@example.com"
    assert contact["phone"] == "+1-555-312-8842"
    assert contact["linkedin"] == "linkedin.com/in/ananya-sharma-21"
    assert contact["github"] == "github.com/ananyasharma"
    assert contact["name"] is not None

    skills = parsed["skills"]["all"]
    for expected in ("Python", "Flask", "scikit-learn", "NLTK", "spaCy", "C++", "Docker", "PostgreSQL"):
        assert expected in skills

    assert len(parsed["education"]) == 1
    assert "M.S." in (parsed["education"][0]["degree"] or "")
    assert parsed["education"][0]["year"] == "2021"
    assert parsed["education"][0]["gpa"] == "3.88/4.0"

    assert len(parsed["experience"]["entries"]) == 2
    assert parsed["experience"]["estimated_years"] >= 4
    assert "entities" in parsed
    assert "ORG" in parsed["entities"]


def test_contact_name_and_location_come_from_header_not_body_ner():
    parsed = parse_resume(GLYPH_HEADER_RESUME)
    contact = parsed["contact"]

    assert contact["name"] == "ARUNKUMAR MENON"
    assert contact["location"] == "Riverton, California"
    assert contact["email"] == "arunkumar.menon@example.com"
    assert contact["phone"] == " +91 90000 12345"
    assert contact["github"] == "https://github.com/Krypton-art"


def test_real_world_contact_and_education_fields():
    parsed = parse_resume(REAL_WORLD_RESUME)

    contact = parsed["contact"]
    assert contact["name"] == "Priya Nathan"
    assert contact["location"] == "Austin, TX"
    assert contact["phone"] == " +91 90000 12345"
    assert contact["github"] == "https://github.com/PriyaCodes"

    assert len(parsed["education"]) == 1
    education = parsed["education"][0]
    assert "Institute of Technology" in (education["institution"] or "")
    assert education["gpa"] == "7.7/10.0"


def test_compact_header_keeps_name_and_location_on_one_line():
    contact = parse_resume(COMPACT_HEADER_RESUME)["contact"]
    assert contact["name"] == "John Smith"
    assert contact["location"] == "Seattle, WA"
    assert contact["github"] == "https://github.com/johnsmith"


def test_non_ascii_location_and_phone_are_extracted():
    contact = parse_resume(NON_ASCII_RESUME)["contact"]
    assert contact["name"] == "Renée Müller"
    assert contact["location"] == "München, Germany"
    assert contact["phone"] == "+49 89 12345678"


def test_role_first_header_falls_back_to_header_ner_for_name():
    contact = parse_resume(ROLE_FIRST_RESUME)["contact"]
    assert contact["name"] == "Jane Doe"
    assert contact["location"] == "Austin, TX"
