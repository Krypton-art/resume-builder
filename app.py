"""Flask web application and REST API for the ML Resume Parser."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template, request, send_from_directory, Response

_ROOT = Path(__file__).resolve().parent
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from resume_parser.classifier import (  # noqa: E402
    DEFAULT_METRICS_PATH,
    DEFAULT_MODEL_PATH,
    ResumeDomainClassifier,
)
from resume_parser.extractor import UnsupportedFormatError, extract_text_from_bytes  # noqa: E402
from resume_parser.nlp_pipeline import parse_resume  # noqa: E402
from resume_builder.exporter import build_docx, export_filename  # noqa: E402
from resume_builder.reviewer import review_document, taxonomy_payload  # noqa: E402
from resume_builder.roaster import roast_document  # noqa: E402
from resume_builder.schema import normalize_document  # noqa: E402

JSON_BODY_CAP = 256 * 1024
JD_CAP = 20 * 1024
PARSE_TEXT_CAP = 200_000
FILENAME_CAP = 200
ASSET_VERSION = "4"

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)
STATIC_IMMUTABLE_CACHE = "public, max-age=31536000, immutable"
STATIC_SHORT_CACHE = "public, max-age=3600"
TAXONOMY_CACHE = "public, max-age=86400"


def create_app(
    model_path: Path = DEFAULT_MODEL_PATH,
    metrics_path: Path = DEFAULT_METRICS_PATH,
) -> Flask:
    """Create and configure the Flask Resume Parser application."""
    app = Flask(
        __name__,
        template_folder=str(_ROOT / "templates"),
        static_folder=str(_ROOT / "static"),
    )
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit
    custom_domain = os.environ.get("APP_DOMAIN", "").strip() or None
    contact_email = os.environ.get("CONTACT_EMAIL", "").strip() or None
    if os.environ.get("TRUST_PROXY", "").strip().lower() in {"1", "true", "yes"}:
        from werkzeug.middleware.proxy_fix import ProxyFix

        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    dataset_path = _ROOT / "data" / "resumes_dataset.csv"
    # Training is deferred to the first prediction (see ResumeDomainClassifier)
    # so startup stays fast on a fresh clone without a trained model.
    classifier = ResumeDomainClassifier(
        model_path=model_path,
        metrics_path=metrics_path,
        dataset_path=dataset_path,
    )

    def _load_metrics() -> dict:
        if Path(metrics_path).exists():
            return json.loads(Path(metrics_path).read_text(encoding="utf-8"))
        return {}

    @app.context_processor
    def inject_site_config() -> dict:
        return {
            "custom_domain": custom_domain,
            "contact_email": contact_email,
            "asset_version": ASSET_VERSION,
        }

    def _json_error(code: str, message: str, status: int, fields: dict | None = None):
        error = {"code": code, "message": message}
        if fields:
            error["fields"] = fields
        return jsonify({"error": error}), status

    def _error_response(code: str, title: str, message: str, status: int):
        if request.path.startswith("/api/"):
            return _json_error(code, message, status)
        return render_template("error.html", title=title, message=message), status

    def _same_origin(url: str) -> bool:
        if not url or url == "null":
            return False
        parsed = urlparse(url)
        return parsed.scheme in {"http", "https"} and parsed.netloc.lower() == request.host.lower()

    @app.before_request
    def enforce_same_origin():
        """Block cross-site state-changing requests (the app has no cookies/auth)."""
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        if request.headers.get("Sec-Fetch-Site", "").lower() == "cross-site":
            return _json_error("cross_origin_forbidden", "Cross-origin requests are not allowed.", 403)
        origin = request.headers.get("Origin")
        if origin is not None:
            if not _same_origin(origin):
                return _json_error("cross_origin_forbidden", "Cross-origin requests are not allowed.", 403)
        else:
            referer = request.headers.get("Referer")
            if referer and not _same_origin(referer):
                return _json_error("cross_origin_forbidden", "Cross-origin requests are not allowed.", 403)
        return None

    @app.after_request
    def apply_security_and_cache_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()"
        )
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Content-Security-Policy", CSP_POLICY)
        if request.is_secure:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )

        if request.path == "/api/taxonomy" and request.method == "GET" and response.status_code == 200:
            response.headers["Cache-Control"] = TAXONOMY_CACHE
        elif request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif request.path.startswith("/static/"):
            response.headers["Cache-Control"] = (
                STATIC_IMMUTABLE_CACHE if "v" in request.args else STATIC_SHORT_CACHE
            )
        elif request.path == "/favicon.ico":
            response.headers["Cache-Control"] = "public, max-age=86400"
        else:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(404)
    def handle_not_found(_err):
        return _error_response(
            "not_found", "Page not found", "The page or endpoint you requested does not exist.", 404
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return _error_response(
            "method_not_allowed", "Method not allowed", "That HTTP method is not supported here.", 405
        )

    @app.errorhandler(413)
    def handle_too_large(_err):
        return _error_response(
            "payload_too_large", "Request too large", "The uploaded file or request body is too large.", 413
        )

    @app.errorhandler(500)
    def handle_server_error(_err):
        return _error_response(
            "internal_error", "Something went wrong", "The server could not complete that request.", 500
        )

    def _bounded_json():
        if not request.is_json:
            return None, _json_error(
                "unsupported_media_type", "Expected an application/json request body.", 415
            )
        if request.content_length is not None and request.content_length > JSON_BODY_CAP:
            return None, _json_error("payload_too_large", "Request body is too large.", 413)
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return None, _json_error("invalid_json", "Expected a JSON object.", 400)
        return payload, None

    @app.get("/")
    def index():
        return render_template("index.html", metrics=_load_metrics())

    @app.get("/builder")
    def builder():
        return render_template("builder.html")

    @app.get("/api/taxonomy")
    def taxonomy():
        response = jsonify(taxonomy_payload())
        response.headers["Cache-Control"] = TAXONOMY_CACHE
        return response

    @app.post("/api/review")
    def review_endpoint():
        payload, error = _bounded_json()
        if error:
            return error
        try:
            doc = normalize_document(payload.get("document"))
        except ValueError as err:
            code = str(err).split(":", 1)[0]
            return _json_error(code, "Document failed validation.", 400)
        jd = str(payload.get("jobDescription") or "")
        if len(jd) > JD_CAP:
            return _json_error("job_description_too_large", "Job description is too large.", 413)
        result = review_document(doc, jd)
        if "revision" in payload:
            result["revision"] = payload["revision"]
        return jsonify(result)

    @app.post("/api/roast")
    def roast_endpoint():
        payload, error = _bounded_json()
        if error:
            return error
        try:
            doc = normalize_document(payload.get("document"))
        except ValueError as err:
            code = str(err).split(":", 1)[0]
            return _json_error(code, "Document failed validation.", 400)
        jd = str(payload.get("jobDescription") or "")
        if len(jd) > JD_CAP:
            return _json_error("job_description_too_large", "Job description is too large.", 413)
        return jsonify(roast_document(doc, jd))

    @app.post("/api/export/docx")
    def export_docx_endpoint():
        payload, error = _bounded_json()
        if error:
            return error
        try:
            doc = normalize_document(payload.get("document"))
        except ValueError as err:
            code = str(err).split(":", 1)[0]
            return _json_error(code, "Document failed validation.", 400)
        data = build_docx(doc, template=payload.get("template"))
        filename = export_filename(doc["contact"]["name"])
        headers = {"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"}
        return Response(data, mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers=headers)

    @app.get("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.get("/terms")
    def terms():
        return render_template("terms.html")

    @app.get("/favicon.ico")
    def favicon_ico():
        return send_from_directory(
            app.static_folder,
            "favicon.svg",
            mimetype="image/svg+xml",
        )

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "model_loaded": classifier.is_ready()})

    @app.get("/api/metrics")
    def metrics():
        return jsonify(_load_metrics())

    @app.post("/api/parse")
    def parse_endpoint():
        raw_text = ""
        filename = None

        if "file" in request.files and request.files["file"].filename:
            uploaded = request.files["file"]
            filename = uploaded.filename or "resume.txt"
            if len(filename) > FILENAME_CAP:
                return jsonify({"error": f"Filename is too long ({FILENAME_CAP} character limit)."}), 400
            data = uploaded.read()
            if not data:
                return jsonify({"error": "Uploaded file is empty."}), 400
            try:
                raw_text = extract_text_from_bytes(data, filename)
            except UnsupportedFormatError as err:
                return jsonify({"error": str(err)}), 400
            except Exception as err:
                return jsonify({"error": f"Failed to read file '{filename}': {err}"}), 400
        elif request.is_json:
            payload = request.get_json(silent=True) or {}
            raw_text = str(payload.get("text", "")).strip()
        else:
            raw_text = str(request.form.get("text", "")).strip()

        if not raw_text:
            return jsonify({"error": "Provide a PDF/DOCX/TXT file or non-empty resume text."}), 400
        if len(raw_text) > PARSE_TEXT_CAP:
            return jsonify({
                "error": f"Resume text is too large ({PARSE_TEXT_CAP:,} character limit)."
            }), 413

        parsed = parse_resume(raw_text)
        classification = classifier.predict(raw_text)
        return jsonify({
            "filename": filename,
            "classification": classification,
            "parsed": parsed,
            "text_preview": raw_text[:600],
        })

    return app


def serve(host: str = "127.0.0.1", port: int = 5000) -> None:
    """Serve the app with a threaded server and graceful SIGINT/SIGTERM shutdown."""
    import signal
    import threading
    from werkzeug.serving import make_server

    server = make_server(host, port, app, threaded=True)

    def _request_shutdown(_signum, _frame):
        threading.Thread(target=server.shutdown, daemon=True).start()

    for name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, name, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, _request_shutdown)
        except (ValueError, OSError):
            pass

    try:
        server.serve_forever()
    finally:
        server.server_close()


app = create_app()

if __name__ == "__main__":
    serve(
        host=os.environ.get("HOST", "127.0.0.1").strip() or "127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
    )
