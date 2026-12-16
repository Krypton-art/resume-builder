"""Builder HTTP route contracts: RED phase."""
from __future__ import annotations

from pathlib import Path

from app import create_app
from resume_builder.schema import normalize_document

ROOT = Path(__file__).resolve().parents[1]


def minimal_doc():
    return normalize_document({
        "version": 1,
        "contact": {"name": "Ada", "email": "ada@example.com"},
        "summary": "Engineer",
        "experience": [{"id": "e1", "role": "Engineer", "bullets": ["Built systems."]}],
        "skills": [{"category": "Languages", "items": ["Python"]}],
    })


def test_builder_page_and_asset_routes():
    app = create_app()
    client = app.test_client()
    res = client.get("/builder")
    assert res.status_code == 200
    assert b"builder/main.js" in res.data
    css = client.get("/static/builder.css")
    assert css.status_code == 200


def test_builder_links_its_stylesheet():
    app = create_app()
    client = app.test_client()
    html = client.get("/builder").data.decode("utf-8")
    assert "/static/builder.css" in html


def test_review_route_returns_typed_payload():
    app = create_app()
    client = app.test_client()
    res = client.post("/api/review", json={"document": minimal_doc(), "jobDescription": "Python"})
    assert res.status_code == 200
    data = res.get_json()
    assert "score" in data and "issues" in data and "keywordMatch" in data


def test_export_docx_route_headers_and_bytes():
    app = create_app()
    client = app.test_client()
    res = client.post("/api/export/docx", json={"document": minimal_doc()})
    assert res.status_code == 200
    assert res.data[:2] == b"PK"
    assert "attachment" in res.headers["Content-Disposition"]


def test_new_endpoint_errors_use_typed_envelope():
    app = create_app()
    client = app.test_client()
    res = client.post("/api/review", json={"document": {"version": 99}})
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"]["code"] == "unsupported_version"


def test_taxonomy_route_is_light():
    app = create_app()
    client = app.test_client()
    res = client.get("/api/taxonomy")
    assert res.status_code == 200
    data = res.get_json()
    assert "Python" in data["categories"]["Languages"]


def test_parse_legacy_error_shape_unchanged():
    app = create_app()
    client = app.test_client()
    res = client.post("/api/parse", json={"text": "  "})
    assert res.status_code == 400
    assert isinstance(res.get_json()["error"], str)


def test_index_has_build_from_scratch_cta_and_builder_handoff_button():
    app = create_app()
    client = app.test_client()
    html = client.get("/").data.decode("utf-8")

    assert 'href="/builder"' in html
    assert "Build from scratch" in html
    assert 'id="openInBuilder"' in html
    assert "Open in Builder" in html


def test_builder_has_undo_redo_and_named_draft_controls():
    app = create_app()
    client = app.test_client()
    html = client.get("/builder").data.decode("utf-8")

    assert 'id="draft-select"' in html
    assert 'data-action="undo"' in html
    assert 'data-action="redo"' in html
    assert 'data-action="draft-new"' in html
    assert 'data-action="draft-rename"' in html
    assert 'data-action="draft-delete"' in html
    assert 'data-action="draft-duplicate"' in html
    assert 'data-action="draft-delete-all"' in html
    assert 'data-action="backup-all"' in html
    assert 'data-action="sample"' in html
    assert 'id="save-status"' in html
    assert "Background graphics" in html


def test_builder_has_template_select_and_page_fit_warning():
    app = create_app()
    client = app.test_client()
    html = client.get("/builder").data.decode("utf-8")
    assert 'id="template-select"' in html
    assert 'id="page-fit-warning"' in html


def test_export_docx_route_accepts_modern_template():
    import io
    import zipfile

    app = create_app()
    client = app.test_client()
    res = client.post("/api/export/docx", json={"document": minimal_doc(), "template": "modern"})
    assert res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res.data)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "1D5FD8" in xml


def test_builder_review_offers_one_click_missing_skills_and_import_checks():
    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert "dataset.skill" in main_js
    assert "please review" in main_js
    assert "no email found" in main_js
    assert "importAllDrafts" in main_js


def test_editor_supports_adding_and_removing_bullets_and_items():
    editors_js = (ROOT / "static" / "builder" / "editors.js").read_text(encoding="utf-8")
    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert "addBullet" in editors_js
    assert "removeBullet" in editors_js
    assert "addItem" in editors_js
    assert "removeItem" in editors_js
    assert "addBullet" in main_js
    assert "removeItem" in main_js


def test_print_page_size_is_explicit_a4_matching_fit_estimate():
    css = (ROOT / "static" / "builder.css").read_text(encoding="utf-8")
    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert "size: A4" in css
    assert "width * 1.5" in main_js


def test_ci_workflow_pinned_requirements_and_badge():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "pytest -q" in workflow
    assert "js_drafts_check.mjs" in workflow

    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    for package in ("flask", "scikit-learn", "spacy", "pymupdf"):
        assert any(line.startswith(f"{package}==") for line in requirements.splitlines())

    lock = (ROOT / "requirements.lock.txt").read_text(encoding="utf-8")
    assert "flask==" in lock
    assert "spacy==" in lock
    assert "git-filter-repo" not in lock
    assert "requirements.lock.txt" in workflow

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "actions/workflows/ci.yml/badge.svg" in readme


def test_parser_and_builder_share_handoff_key_and_storage_flow():
    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")

    assert "resume-builder:handoff-v1" in app_js
    assert "resume-builder:handoff-v1" in main_js
    assert "sessionStorage.setItem" in app_js
    assert "sessionStorage.getItem" in main_js
    assert "sessionStorage.removeItem" in main_js
