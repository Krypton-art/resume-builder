"""Tests for NLTK preprocessing, spaCy NER, and structured resume parsing."""
from __future__ import annotations

import re
from pathlib import Path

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
♂phone +91 90000 12345 |✉ arunkumar.menon@example.com |/github Krypton-art |♂¶ap-¶arker Riverton, California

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


PHONE_DATE_RANGE_RESUME = """Jane Doe
jane.doe@example.com

EXPERIENCE
Software Engineer | Acme Corp (01.2020 - 12.2021)
- Built APIs.
"""


PHONE_NEWLINE_RESUME = """Jane Doe
+1 555 123 4567
123 Main St
jane.doe@example.com

SUMMARY
Engineer.
"""


BARE_PHONE_RESUME = """Jane Doe
5551234567
jane.doe@example.com

SUMMARY
Engineer.
"""


ROLE_COMMA_LOCATION_RESUME = """Jane Doe | Software Engineer, Backend | Austin, TX
jane.doe@example.com

SUMMARY
Engineer.
"""


ROLE_LINE_LOCATION_RESUME = """Jane Doe
Software Engineer, Google
Austin, TX
jane.doe@example.com

SUMMARY
Engineer.
"""


LOWERCASE_LOCATION_RESUME = """Jane Doe
bengaluru, india
jane.doe@example.com

SUMMARY
Engineer.
"""


TITLE_FIRST_RESUME = """SENIOR SOFTWARE ENGINEER
Jane Doe
Austin, TX
jane.doe@example.com

SUMMARY
Engineer.
"""


EUROPASS_TITLE_RESUME = """Europass Curriculum Vitae
Jane Doe
Austin, TX
jane.doe@example.com

SUMMARY
Engineer.
"""


COMMA_NAME_RESUME = """Doe, Jane
Austin, TX
jane.doe@example.com

SUMMARY
Engineer.
"""


GITHUB_ACTIONS_RESUME = """Jane Doe
jane.doe@example.com | GitHub Actions

SUMMARY
Engineer building CI workflows with GitHub Actions.
"""


GITHUB_HEADER_HANDLE_RESUME = """Jane Doe
jane.doe@example.com | github janedoe

PROJECTS
Toolkit | github.com/someoneelse/toolkit
- Built a CLI tool.
"""


EDU_ABBREV_RESUME = """Jane Doe
jane.doe@example.com

EDUCATION
B.S. in Computer Science, MIT, 2019
B.Tech in Computer Science, IIT Bombay, 2020
"""


EDU_SCHOOL_PSYCHOLOGY_RESUME = """Jane Doe
jane.doe@example.com

EDUCATION
M.S. in School Psychology
"""


EDU_INSTITUTION_FIRST_RESUME = """Jane Doe
jane.doe@example.com

EDUCATION
Massachusetts Institute of Technology, 2019
B.S. in Computer Science
"""


EDU_WITHOUT_HEADER_RESUME = """Jane Doe
jane.doe@example.com

SUMMARY
Engineer.

B.S. in Computer Science
Massachusetts Institute of Technology, 2019
"""


EDU_COURSEWORK_RESUME = """Jane Doe
jane.doe@example.com

EDUCATION
Bachelor of Technology in Computer Science
Institute of Technology, 2020
Coursework: Data Structures & Algorithms, DBMS, Operating Systems
Higher Secondary Education (12th) 2018
D.A.V Public School
"""


COMPLETENESS_RESUME = """Jane Doe
jane.doe@example.com

SUMMARY
Machine learning engineer building NLP pipelines with Python.
Second sentence about APIs.

PROJECTS
Resume Classifier Service | https://github.com/example/resume-classifier
- Built a Flask classifier API.
- Added spaCy NER extraction.
Portfolio Website
- Built a personal site with React.
Chat App
(simple demo)
- Built chat UI.

CERTIFICATIONS
AWS Certified Cloud Practitioner - Amazon | 2023
Google Data Analytics Certificate 2022
Web Development Bootcamp - HTML, CSS, JavaScript, React 2024
Full Stack Web Development: freeCodeCamp (2025) | Comprehensive course covering HTML, CSS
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
    assert contact["phone"] == "+91 90000 12345"
    assert contact["github"] == "https://github.com/Krypton-art"


def test_real_world_contact_and_education_fields():
    parsed = parse_resume(REAL_WORLD_RESUME)

    contact = parsed["contact"]
    assert contact["name"] == "Priya Nathan"
    assert contact["location"] == "Austin, TX"
    assert contact["phone"] == "+91 90000 12345"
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


def test_phone_does_not_match_date_ranges_or_bleed_across_lines():
    assert parse_resume(PHONE_DATE_RANGE_RESUME)["contact"]["phone"] is None
    assert parse_resume(PHONE_NEWLINE_RESUME)["contact"]["phone"] == "+1 555 123 4567"


def test_bare_ten_digit_phone_is_extracted():
    assert parse_resume(BARE_PHONE_RESUME)["contact"]["phone"] == "5551234567"


def test_location_skips_role_fragments_and_prefers_trailing_fields():
    first = parse_resume(ROLE_COMMA_LOCATION_RESUME)["contact"]
    assert first["location"] == "Austin, TX"

    second = parse_resume(ROLE_LINE_LOCATION_RESUME)["contact"]
    assert second["location"] == "Austin, TX"


def test_lowercase_location_is_normalized():
    assert parse_resume(LOWERCASE_LOCATION_RESUME)["contact"]["location"] == "Bengaluru, India"


def test_title_first_header_is_not_taken_as_name():
    for resume in (TITLE_FIRST_RESUME, EUROPASS_TITLE_RESUME):
        contact = parse_resume(resume)["contact"]
        assert contact["name"] == "Jane Doe"
        assert contact["location"] == "Austin, TX"


def test_last_comma_first_name_is_normalized():
    assert parse_resume(COMMA_NAME_RESUME)["contact"]["name"] == "Jane Doe"


def test_github_ignores_product_names_and_prefers_header_handle():
    assert parse_resume(GITHUB_ACTIONS_RESUME)["contact"]["github"] is None
    contact = parse_resume(GITHUB_HEADER_HANDLE_RESUME)["contact"]
    assert contact["github"] == "https://github.com/janedoe"


def test_education_recognizes_abbreviations_and_avoids_degree_title_false_positive():
    entries = parse_resume(EDU_ABBREV_RESUME)["education"]
    assert len(entries) == 2
    assert entries[0]["institution"] == "MIT"
    assert entries[1]["institution"] == "IIT Bombay"

    psychology = parse_resume(EDU_SCHOOL_PSYCHOLOGY_RESUME)["education"]
    assert len(psychology) == 1
    assert psychology[0]["institution"] is None


def test_education_pairs_degree_and_institution_in_either_order_and_without_header():
    first = parse_resume(EDU_INSTITUTION_FIRST_RESUME)["education"]
    assert len(first) == 1
    assert "B.S." in (first[0]["degree"] or "")
    assert first[0]["institution"] == "Massachusetts Institute of Technology"
    assert first[0]["year"] == "2019"

    fallback = parse_resume(EDU_WITHOUT_HEADER_RESUME)["education"]
    assert len(fallback) == 1
    assert "B.S." in (fallback[0]["degree"] or "")
    assert fallback[0]["institution"] == "Massachusetts Institute of Technology"
    assert fallback[0]["year"] == "2019"


def test_education_ignores_coursework_and_keeps_school_year():
    entries = parse_resume(EDU_COURSEWORK_RESUME)["education"]
    assert len(entries) == 2
    assert entries[0]["institution"] == "Institute of Technology"
    assert entries[1]["institution"] == "D.A.V Public School"
    assert entries[1]["year"] == "2018"


EDU_SPLIT_LINES_RESUME = """Jane Doe
jane.doe@example.com

EDUCATION
Bachelor of Technology in Computer Science
Expected June 2026
Institute of Technology
CGPA: 7.7/10.0
"""


def test_education_pairs_split_degree_lines_and_detail_lines():
    entries = parse_resume(EDU_SPLIT_LINES_RESUME)["education"]
    assert len(entries) == 1
    assert "Bachelor of Technology" in (entries[0]["degree"] or "")
    assert entries[0]["institution"] == "Institute of Technology"
    assert entries[0]["year"] == "2026"
    assert entries[0]["gpa"] == "7.7/10.0"


def test_parse_resume_extracts_summary_projects_and_certifications():
    parsed = parse_resume(COMPLETENESS_RESUME)

    assert parsed["summary"] == (
        "Machine learning engineer building NLP pipelines with Python. "
        "Second sentence about APIs."
    )

    projects = parsed["projects"]
    assert len(projects) == 3
    assert projects[0]["name"] == "Resume Classifier Service"
    assert projects[0]["link"] == "https://github.com/example/resume-classifier"
    assert projects[0]["bullets"] == ["Built a Flask classifier API.", "Added spaCy NER extraction."]
    assert projects[1]["name"] == "Portfolio Website"
    assert projects[1]["link"] == ""
    assert projects[1]["bullets"] == ["Built a personal site with React."]
    assert projects[2]["name"] == "Chat App (simple demo)"
    assert projects[2]["bullets"] == ["Built chat UI."]

    certifications = parsed["certifications"]
    assert len(certifications) == 4
    assert certifications[0] == {
        "name": "AWS Certified Cloud Practitioner",
        "issuer": "Amazon",
        "year": "2023",
    }
    assert certifications[1] == {
        "name": "Google Data Analytics Certificate",
        "issuer": "",
        "year": "2022",
    }
    assert certifications[2] == {
        "name": "Web Development Bootcamp - HTML, CSS, JavaScript, React",
        "issuer": "",
        "year": "2024",
    }
    assert certifications[3] == {
        "name": "Full Stack Web Development",
        "issuer": "freeCodeCamp",
        "year": "2025",
    }


GLYPH_PROJECTS_RESUME = """Jane Doe
jane.doe@example.com

PROJECTS
Alpha System |Python, Flask 2024
� Built the alpha system for tracking
records and reporting.
� Added charts.
Beta Tool
- Built beta tool.
"""


def test_projects_handle_glyph_bullets_and_wrapped_continuations():
    parsed = parse_resume(GLYPH_PROJECTS_RESUME)
    projects = parsed["projects"]
    assert len(projects) == 2
    assert projects[0]["name"] == "Alpha System"
    assert projects[0]["link"] == ""
    assert projects[0]["bullets"] == [
        "Built the alpha system for tracking records and reporting.",
        "Added charts.",
    ]
    assert projects[1]["name"] == "Beta Tool"
    assert projects[1]["bullets"] == ["Built beta tool."]


def test_builtin_sample_resumes_in_app_js_still_parse():
    source = (Path(__file__).resolve().parents[1] / "static" / "app.js").read_text(encoding="utf-8")
    samples_block = source.split("const SAMPLES = {", 1)[1].split("};", 1)[0]
    samples = re.findall(r"`([^`]+)`", samples_block)
    assert len(samples) == 3

    expected = [
        ("Ananya Sharma", "Bengaluru, India", "github.com/ananyasharma", "Indian Institute of Technology Delhi"),
        ("Ethan Miller", "Seattle, WA", "github.com/ethanmiller", "University of Washington"),
        ("Neha Kapoor", "Austin, TX", None, "Georgia Institute of Technology"),
    ]
    for text, (name, location, github, institution) in zip(samples, expected):
        parsed = parse_resume(text)
        contact = parsed["contact"]
        assert contact["name"] == name
        assert contact["location"] == location
        assert contact["github"] == github
        assert len(parsed["education"]) == 1
        assert parsed["education"][0]["institution"] == institution
