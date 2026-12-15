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
