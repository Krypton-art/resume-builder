"""Deterministic resume roaster: unit and route contracts."""
from __future__ import annotations

from app import create_app
from resume_builder.roaster import roast_document
from resume_builder.schema import normalize_document


def weak_doc():
    return normalize_document({
        "version": 1,
        "contact": {"name": "Ada", "phone": "+1 555 0100"},
        "summary": "",
        "experience": [{
            "role": "Engineer",
            "company": "Acme",
            "bullets": ["Responsible for stuff.", "Helped with things."],
        }],
        "skills": [],
    })


def strong_doc():
    return normalize_document({
        "version": 1,
        "contact": {
            "name": "Ada Lovelace",
            "title": "Backend Engineer",
            "email": "ada@example.com",
            "phone": "+1 555 0100",
            "location": "London, UK",
            "linkedin": "https://linkedin.com/in/ada",
            "github": "https://github.com/ada",
        },
        "summary": "Backend engineer with 6 years building Python APIs and data pipelines.",
        "experience": [{
            "role": "Senior Backend Engineer",
            "company": "Analytical Engines",
            "start": "2021",
            "end": "",
            "current": True,
            "bullets": [
                "Built Python APIs serving 10k requests per minute.",
                "Reduced p95 latency by 35% across 12 services.",
            ],
        }],
        "education": [{
            "degree": "B.S. in Computer Science",
            "institution": "University of London",
            "year": "2019",
            "gpa": "3.9/4.0",
        }],
        "projects": [{
            "name": "Resume Parser",
            "link": "https://github.com/ada/resume-parser",
            "bullets": ["Automated extraction for 500 sample resumes."],
        }],
        "skills": [
            {"category": "Languages", "items": ["Python", "SQL"]},
            {"category": "Tools", "items": ["Docker", "Flask"]},
        ],
        "certifications": [{
            "name": "AWS Certified Cloud Practitioner",
            "issuer": "Amazon",
            "year": "2023",
        }],
    })


def burn_rules(result):
    return {burn["rule"] for burn in result["burns"]}


def test_empty_resume_gets_a_charcoal_roast():
    result = roast_document(normalize_document({"version": 1}))
    assert 0 <= result["heat"] <= 100
    assert result["heat"] >= 70
    assert "empty_resume" in burn_rules(result)
    assert result["burns"]
    for burn in result["burns"]:
        assert burn["roast"].strip()
        assert burn["fix"].strip()


def test_weak_resume_triggers_specific_burns_with_fixes():
    result = roast_document(weak_doc())
    rules = burn_rules(result)
    assert "missing_email" in rules
    assert "missing_summary" in rules
    assert "weak_bullet_start" in rules
    assert "unquantified_bullet" in rules
    assert "no_skills" in rules
    assert "no_education" in rules
    assert result["heat"] > 40
    assert result["label"]
    assert result["verdict"]
    assert result["title"]


def test_strong_resume_gets_light_toast_not_insults():
    result = roast_document(strong_doc())
    rules = burn_rules(result)
    for bad in ("missing_email", "missing_summary", "weak_bullet_start", "unquantified_bullet", "no_skills", "no_education", "empty_resume"):
        assert bad not in rules
    assert result["heat"] < 30
    assert result["burns"]
    assert "practically unroastable" in result["label"].lower() or "lightly toasted" in result["label"].lower()


def test_job_description_gap_is_called_out_with_missing_terms():
    result = roast_document(strong_doc(), "Kubernetes Terraform Go cloud platform")
    gap = [b for b in result["burns"] if b["rule"] == "keyword_gap"]
    assert gap
    joined = (gap[0]["roast"] + " " + gap[0]["fix"]).lower()
    assert "kubernetes" in joined or "terraform" in joined


def test_buzzword_summary_is_roasted():
    doc = normalize_document({
        "version": 1,
        "contact": {"name": "Ada", "email": "ada@example.com"},
        "summary": "Passionate results-driven team player with synergy and a dynamic mindset.",
    })
    assert "buzzword_summary" in burn_rules(roast_document(doc))


def test_roast_is_brutal_but_still_actionable():
    result = roast_document(weak_doc())
    assert result["title"].lower().startswith("brutal roast")
    joined = " ".join(b["roast"] for b in result["burns"]).lower()
    assert "carrier pigeon" in joined
    assert all(b["fix"].strip() for b in result["burns"])


def test_roast_is_deterministic():
    doc = weak_doc()
    assert roast_document(doc, "Python") == roast_document(doc, "Python")


def test_roast_route_returns_payload_and_validates_input():
    app = create_app()
    client = app.test_client()

    res = client.post("/api/roast", json={"document": weak_doc(), "jobDescription": "Python"})
    assert res.status_code == 200
    data = res.get_json()
    assert "burns" in data and "heat" in data and "verdict" in data
    assert "no-store" in res.headers["Cache-Control"]

    invalid = client.post("/api/roast", json={"document": {"version": 99}})
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "unsupported_version"

    wrong_type = client.post("/api/roast", data="{}", content_type="text/plain")
    assert wrong_type.status_code == 415

    cross = client.post(
        "/api/roast",
        json={"document": {"version": 1}},
        headers={"Origin": "https://evil.example"},
    )
    assert cross.status_code == 403

    huge_jd = client.post(
        "/api/roast",
        json={"document": {"version": 1}, "jobDescription": "x" * (20 * 1024 + 1)},
    )
    assert huge_jd.status_code == 413
    assert huge_jd.get_json()["error"]["code"] == "job_description_too_large"


def test_builder_has_roast_button_and_panel():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    html = (root / "templates" / "builder.html").read_text(encoding="utf-8")
    assert 'data-action="roast"' in html
    assert 'id="roast-panel"' in html
    assert "merciless" in html.lower()
    main_js = (root / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert "apiRoast" in main_js
    assert "renderRoast" in main_js
