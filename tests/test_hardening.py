"""Hardening contracts: security headers, caching, origin checks, validation, errors."""
from __future__ import annotations

import io
from pathlib import Path

from app import JSON_BODY_CAP, create_app

ROOT = Path(__file__).resolve().parents[1]


def test_security_headers_on_html_and_api():
    app = create_app()
    client = app.test_client()
    for path in ("/", "/privacy", "/api/health", "/api/metrics"):
        res = client.get(path)
        assert res.status_code == 200
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["X-Frame-Options"] == "DENY"
        assert res.headers["Referrer-Policy"] == "no-referrer"
        assert "camera=()" in res.headers["Permissions-Policy"]
        assert res.headers["Cross-Origin-Opener-Policy"] == "same-origin"
        csp = res.headers["Content-Security-Policy"]
        assert "default-src 'self'" in csp
        assert "script-src 'self'" in csp
        assert "style-src 'self'" in csp
        assert "object-src 'none'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "base-uri 'none'" in csp
        assert "unsafe-inline" not in csp


def test_hsts_only_on_secure_requests():
    app = create_app()
    client = app.test_client()
    plain = client.get("/")
    assert "Strict-Transport-Security" not in plain.headers
    secure = client.get("/api/health", base_url="https://localhost")
    assert "max-age=31536000" in secure.headers["Strict-Transport-Security"]


def test_cache_headers_for_html_static_and_api():
    app = create_app()
    client = app.test_client()

    html = client.get("/")
    assert "no-store" in html.headers["Cache-Control"]

    versioned = client.get("/static/style.css?v=5")
    assert "immutable" in versioned.headers["Cache-Control"]
    assert "max-age=31536000" in versioned.headers["Cache-Control"]

    unversioned = client.get("/static/style.css")
    assert "max-age=3600" in unversioned.headers["Cache-Control"]
    assert "immutable" not in unversioned.headers["Cache-Control"]

    taxonomy = client.get("/api/taxonomy")
    assert "max-age=86400" in taxonomy.headers["Cache-Control"]

    health = client.get("/api/health")
    assert "no-store" in health.headers["Cache-Control"]

    review = client.post("/api/review", json={"document": {"version": 1}})
    assert "no-store" in review.headers["Cache-Control"]


def test_cross_origin_posts_are_rejected_and_same_origin_allowed():
    app = create_app()
    client = app.test_client()
    doc = {"document": {"version": 1}}

    evil = client.post("/api/review", json=doc, headers={"Origin": "https://evil.example"})
    assert evil.status_code == 403
    assert evil.get_json()["error"]["code"] == "cross_origin_forbidden"

    opaque = client.post("/api/review", json=doc, headers={"Origin": "null"})
    assert opaque.status_code == 403

    fetch_site = client.post("/api/review", json=doc, headers={"Sec-Fetch-Site": "cross-site"})
    assert fetch_site.status_code == 403

    same = client.post("/api/review", json=doc, headers={"Origin": "http://localhost"})
    assert same.status_code == 200

    no_origin = client.post("/api/review", json=doc)
    assert no_origin.status_code == 200

    bad_referer = client.post("/api/review", json=doc, headers={"Referer": "https://evil.example/page"})
    assert bad_referer.status_code == 403


def test_json_endpoints_require_json_content_type():
    app = create_app()
    client = app.test_client()
    res = client.post("/api/review", data='{"document": {"version": 1}}', content_type="text/plain")
    assert res.status_code == 415
    assert res.get_json()["error"]["code"] == "unsupported_media_type"

    res_export = client.post("/api/export/docx", data="{}", content_type="text/plain")
    assert res_export.status_code == 415


def test_error_handlers_use_typed_envelopes_for_api_and_html_for_pages():
    app = create_app()
    client = app.test_client()

    missing_api = client.get("/api/nope")
    assert missing_api.status_code == 404
    assert missing_api.get_json()["error"]["code"] == "not_found"

    method = client.get("/api/review")
    assert method.status_code == 405
    assert method.get_json()["error"]["code"] == "method_not_allowed"

    missing_page = client.get("/nope")
    assert missing_page.status_code == 404
    assert "text/html" in missing_page.content_type
    assert "Page not found" in missing_page.data.decode("utf-8")
    assert "Traceback" not in missing_page.data.decode("utf-8")

    oversized = client.post(
        "/api/review",
        data=b"x" * (JSON_BODY_CAP + 10),
        content_type="application/json",
    )
    assert oversized.status_code == 413
    assert oversized.get_json()["error"]["code"] == "payload_too_large"


def test_upload_size_limit_returns_typed_json_413():
    app = create_app()
    app.config["MAX_CONTENT_LENGTH"] = 128
    client = app.test_client()
    res = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(b"a" * 512), "resume.txt")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 413
    assert res.get_json()["error"]["code"] == "payload_too_large"


def test_parse_text_and_filename_validation_caps():
    app = create_app()
    client = app.test_client()

    too_long_text = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(b"a" * 200_001), "long.txt")},
        content_type="multipart/form-data",
    )
    assert too_long_text.status_code == 413
    assert isinstance(too_long_text.get_json()["error"], str)
    assert "too large" in too_long_text.get_json()["error"].lower()

    long_name = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(b"Jane Doe\nEngineer"), "x" * 250 + ".txt")},
        content_type="multipart/form-data",
    )
    assert long_name.status_code == 400
    assert isinstance(long_name.get_json()["error"], str)
    assert "filename" in long_name.get_json()["error"].lower()


def test_pages_have_no_inline_styles_or_scripts_for_csp():
    app = create_app()
    client = app.test_client()
    for path in ("/", "/privacy", "/terms"):
        html = client.get(path).data.decode("utf-8")
        assert 'style="' not in html
        assert "<script>" not in html
    main_js = (ROOT / "static" / "builder" / "main.js").read_text(encoding="utf-8")
    assert 'style="' not in main_js
    assert "innerHTML" not in main_js


def test_serve_helper_uses_graceful_shutdown_server():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "make_server" in source
    assert "server.shutdown" in source
    assert "SIGTERM" in source
