"""Contract tests for ResumeDocument schema: RED phase."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from resume_builder.schema import normalize_document

ROOT = Path(__file__).resolve().parents[1]


def minimal_doc(**overrides):
    doc = {
        "version": 1,
        "contact": {"name": "Ada", "email": "ada@example.com"},
        "summary": "Builds things.",
        "experience": [],
        "education": [],
        "projects": [],
        "skills": [],
        "certifications": [],
    }
    doc.update(overrides)
    return doc


def test_control_chars_and_unsafe_links_are_sanitized():
    doc = minimal_doc(
        summary="Hello\x00World\x0b",
        contact={
            "name": "Ada",
            "linkedin": "javascript:alert(1)",
            "website": "https://example.com",
        },
        projects=[{"id": "p1", "name": "P", "link": "JaVaScRiPt:alert(2)", "bullets": []}],
    )
    out = normalize_document(doc)
    assert out["summary"] == "HelloWorld"
    assert out["contact"]["linkedin"] == ""
    assert out["contact"]["website"] == "https://example.com"
    assert out["projects"][0]["link"] == ""


def test_bare_domain_urls_get_https_prefix():
    doc = minimal_doc(
        contact={
            "name": "Ada",
            "linkedin": "linkedin.com/in/ada",
            "github": "github.com/ada",
            "website": "www.example.com",
        },
        projects=[{"id": "p1", "name": "P", "link": "github.com/ada/engine", "bullets": []}],
    )
    out = normalize_document(doc)
    assert out["contact"]["linkedin"] == "https://linkedin.com/in/ada"
    assert out["contact"]["github"] == "https://github.com/ada"
    assert out["contact"]["website"] == "https://www.example.com"
    assert out["projects"][0]["link"] == "https://github.com/ada/engine"


def test_missing_and_duplicate_ids_are_repaired():
    doc = minimal_doc(
        experience=[
            {"role": "A", "company": "C", "bullets": []},
            {"id": "x", "role": "B", "company": "D", "bullets": []},
            {"id": "x", "role": "E", "company": "F", "bullets": []},
        ]
    )
    out = normalize_document(doc)
    ids = [e["id"] for e in out["experience"]]
    assert len(set(ids)) == 3
    assert all(isinstance(i, str) and i for i in ids)


def test_caps_are_applied():
    doc = minimal_doc(skills=[{"category": "Languages", "items": ["x" * 3000, "y"]}])
    out = normalize_document(doc)
    assert len(out["skills"][0]["items"][0]) <= 2048


def test_skill_cap_drops_overflow_entries_in_both_runtimes():
    doc = minimal_doc(skills=[
        {"category": "Languages", "items": [f"s{i}" for i in range(40)]},
        {"category": "Web & Frameworks", "items": [f"w{i}" for i in range(40)]},
    ])
    py_out = normalize_document(doc)
    assert sum(len(s["items"]) for s in py_out["skills"]) == 64
    assert len(py_out["skills"]) == 2

    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    root = Path(__file__).resolve().parents[1]
    script = root / "tests" / "js_skill_cap_check.mjs"
    result = subprocess.run([node, str(script)], capture_output=True, text=True, cwd=root)
    assert result.returncode == 0, result.stderr


def test_javascript_schema_matches_python_on_shared_fixture():
    fixture = ROOT / "tests" / "fixtures" / "resume_v1.json"
    assert fixture.exists(), "shared fixture must exist"
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    script = ROOT / "static" / "builder" / "schema.js"
    result = subprocess.run(
        [node, str(ROOT / "tests" / "js_schema_check.mjs")],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stderr


import shutil  # noqa: E402  (kept local to avoid import-order churn in RED phase)
