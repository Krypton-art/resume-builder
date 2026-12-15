"""Builder HTTP route contracts: RED phase."""
from __future__ import annotations

from app import create_app
from resume_builder.schema import normalize_document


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
