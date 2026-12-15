"""Reviewer contract tests: RED phase."""
from __future__ import annotations

import pytest

from resume_builder.reviewer import review_document


def doc_with_bullet(bullet: str, **overrides):
    doc = {
        "version": 1,
        "contact": {"name": "Ada", "email": "ada@example.com", "phone": "", "location": ""},
        "summary": "Engineer",
        "experience": [{
            "id": "exp-1", "role": "Engineer", "company": "Acme", "bullets": [bullet],
        }],
        "education": [{"id": "edu-1", "degree": "BSc", "institution": "Uni"}],
        "projects": [],
        "skills": [{"id": "sk-1", "category": "Languages", "items": ["Python", "SQL"]}],
        "certifications": [],
    }
    doc.update(overrides)
    return doc


def test_weak_bullet_creates_issue_with_stable_id_path():
    result = review_document(doc_with_bullet("responsible for stuff"), "")
    paths = [issue["path"] for issue in result["issues"]]
    assert any(path.startswith("experience.exp-1.bullets.") for path in paths)


def test_keyword_match_when_job_description_present():
    result = review_document(
        doc_with_bullet("Built APIs with Python."),
        "We need Python and Docker.",
    )
    assert "Python" in result["keywordMatch"]["matched"]
    assert "Docker" in result["keywordMatch"]["missing"]


def test_score_without_job_description_is_renormalized():
    result = review_document(doc_with_bullet("Built APIs with Python."), "")
    assert result["keywordMatch"] is None
    assert 0 <= result["score"] <= 100


def test_unquantified_bullet_flagged_and_quantified_bullet_not():
    vague = review_document(doc_with_bullet("Built APIs with Python."), "")
    assert any(issue["rule"] == "unquantified_bullet" for issue in vague["issues"])

    quantified = review_document(
        doc_with_bullet("Built APIs serving 40k users, cutting latency 40%."),
        "",
    )
    assert not any(issue["rule"] == "unquantified_bullet" for issue in quantified["issues"])


def test_phrase_level_jd_match_prefers_phrase_over_scattered_words():
    jd = "Machine learning engineer with Python experience"
    phrased = review_document(doc_with_bullet("Built machine learning models with Python."), jd)
    scattered = review_document(
        doc_with_bullet("Built learning platforms and machine systems with Python."),
        jd,
    )

    assert "machine learning" in phrased["keywordMatch"]["phrases"]["matched"]
    assert "machine learning" in scattered["keywordMatch"]["phrases"]["missing"]
    assert scattered["keywordMatch"]["score"] < phrased["keywordMatch"]["score"]


def test_review_is_deterministic():
    d = doc_with_bullet("Led a team to ship Python services.")
    assert review_document(d, "Python") == review_document(d, "Python")
