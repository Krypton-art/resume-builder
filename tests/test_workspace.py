"""Single-page builder workspace: upload-first UI, no parser page or paste text."""
from __future__ import annotations

import io
from pathlib import Path

from app import create_app

ROOT = Path(__file__).resolve().parents[1]

SAMPLE_RESUME = """Jordan Lee
Software Engineer | Austin, TX
Email: jordan.lee@example.com | Phone: +1-555-010-3344
LinkedIn: linkedin.com/in/jordan-lee | GitHub: github.com/jordanlee

SUMMARY
Software engineer with 4 years building APIs and internal tooling with Python and Flask.

SKILLS
Python, SQL, Flask, Docker, PostgreSQL, Git

EXPERIENCE
Software Engineer | Acme Systems (2022 - Present)
- Built APIs serving 10k requests per minute.
- Reduced p95 latency by 35% across 6 services.

EDUCATION
B.S. in Computer Science, State University (2021)
"""


def test_root_is_builder_workspace_with_upload_and_no_paste():
    client = create_app().test_client()
    res = client.get("/")
    assert res.status_code == 200
    html = res.data.decode("utf-8")

    assert "Resume Builder" in html
    assert "Resume Parser" not in html
    assert 'id="resume-upload"' in html
    assert 'id="upload-panel"' in html
    assert 'id="import-banner"' in html
    assert 'data-action="edit-import"' in html
    assert 'data-action="roast-import"' in html
    assert "Edit resume" in html
    assert "Roast my resume" in html
    assert 'id="roastBtn"' in html

    # The paste-text workflow is gone completely.
    assert "Or paste plain resume text" not in html
    assert 'id="resumeText"' not in html
    assert "Parse Resume" not in html
    assert 'data-sample="ds"' not in html
    assert 'id="openInBuilder"' not in html
    assert ">Parser<" not in html


def test_landing_is_clean_and_import_actions_are_persistent():
    client = create_app().test_client()
    html = client.get("/").data.decode("utf-8")

    assert 'id="start-screen"' in html
    assert 'id="builder-workspace"' in html
    assert 'id="builder-workspace" class="builder-workspace" hidden' in html
    assert 'data-action="dismiss-import"' not in html
    assert ">Dismiss<" not in html

    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert "dismiss-import" not in main_js
    assert "openWorkspace" in main_js
    assert "updateView" in main_js


def test_builder_route_redirects_to_builder_workspace():
    client = create_app().test_client()
    res = client.get("/builder")
    assert res.status_code == 302
    assert res.headers["Location"] == "/"


def test_parse_endpoint_is_file_upload_only():
    client = create_app().test_client()

    json_text = client.post("/api/parse", json={"text": SAMPLE_RESUME})
    assert json_text.status_code == 400
    payload = json_text.get_json()
    assert isinstance(payload["error"], str)
    assert "file" in payload["error"].lower()

    form_text = client.post(
        "/api/parse",
        data={"text": SAMPLE_RESUME},
        content_type="application/x-www-form-urlencoded",
    )
    assert form_text.status_code == 400
    assert "file" in form_text.get_json()["error"].lower()

    upload = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(SAMPLE_RESUME.encode("utf-8")), "jordan_resume.txt")},
        content_type="multipart/form-data",
    )
    assert upload.status_code == 200
    data = upload.get_json()
    assert data["filename"] == "jordan_resume.txt"
    assert data["parsed"]["contact"]["name"] == "Jordan Lee"
    assert "Python" in data["parsed"]["skills"]["all"]


def test_parser_page_assets_are_removed_and_builder_handles_uploads():
    assert not (ROOT / "templates" / "index.html").exists()
    assert not (ROOT / "static" / "app.js").exists()

    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert "/api/parse" in main_js
    assert "createDraftFrom" in main_js
    assert "importParsedPayload" in main_js
    assert "resume-builder:handoff-v1" not in main_js


def test_copy_uses_builder_branding_and_no_paste_language():
    client = create_app().test_client()
    for path in ("/", "/privacy", "/terms"):
        html = client.get(path).data.decode("utf-8")
        assert "Resume Builder" in html
        assert "Resume Parser" not in html
        assert "pasted text" not in html.lower()

    error_html = client.get("/nope").data.decode("utf-8")
    assert "Back to Builder" in error_html
    assert "Back to Parser" not in error_html
