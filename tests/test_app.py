"""Integration tests for the Flask web UI and REST API."""
from __future__ import annotations

import io
from pathlib import Path

from docx import Document

from app import create_app
from resume_parser.classifier import ResumeDomainClassifier


def test_health_index_and_metrics_endpoints():
    app = create_app()
    client = app.test_client()

    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    assert res_health.get_json()["status"] == "ok"

    res_metrics = client.get("/api/metrics")
    assert res_metrics.status_code == 200
    assert res_metrics.get_json()["dataset_size"] >= 200

    res_index = client.get("/")
    assert res_index.status_code == 200
    html = res_index.data.decode("utf-8")
    assert "Resume Builder" in html
    assert "/privacy" in html
    assert "/terms" in html
    assert "favicon.svg" in html
    assert "Made with AI" not in html
    assert "\u2014" not in html

    res_privacy = client.get("/privacy")
    assert res_privacy.status_code == 200
    assert b"Privacy Policy" in res_privacy.data

    res_terms = client.get("/terms")
    assert res_terms.status_code == 200
    assert b"Terms and Conditions" in res_terms.data

    res_favicon = client.get("/favicon.ico")
    assert res_favicon.status_code == 200

    res_css = client.get("/static/style.css")
    assert res_css.status_code == 200
    css = res_css.data.decode("utf-8")
    assert "gradient" not in css.lower()
    assert "999px" not in css


def test_shipped_model_is_tracked_and_loads_eagerly():
    import subprocess

    tracked = subprocess.run(
        ["git", "ls-files", "models/resume_classifier.joblib"],
        capture_output=True, text=True,
        cwd=Path(__file__).resolve().parents[1],
    ).stdout.strip()
    assert tracked == "models/resume_classifier.joblib"

    app = create_app()
    res = app.test_client().get("/api/health")
    assert res.get_json()["model_loaded"] is True


def test_health_reports_unloaded_model_when_model_missing(tmp_path):
    app = create_app(model_path=tmp_path / "missing.joblib", metrics_path=tmp_path / "metrics.json")
    res = app.test_client().get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["model_loaded"] is False


def test_classifier_trains_lazily_on_first_predict(tmp_path):
    dataset = Path(__file__).resolve().parents[1] / "data" / "resumes_dataset.csv"
    classifier = ResumeDomainClassifier(
        model_path=tmp_path / "model.joblib",
        metrics_path=tmp_path / "metrics.json",
        dataset_path=dataset,
    )
    assert classifier.is_ready() is False

    out = classifier.predict(
        "Data Scientist with Python, SQL, machine learning, statistics, "
        "pandas modeling and experimentation experience."
    )
    assert out["predicted_domain"]
    assert out["probabilities"]
    assert classifier.is_ready() is True
    assert (tmp_path / "model.joblib").exists()


def test_custom_domain_canonical_and_footer(monkeypatch):
    monkeypatch.setenv("APP_DOMAIN", "parser.example.com")
    monkeypatch.setenv("CONTACT_EMAIL", "privacy@parser.example.com")
    app = create_app()
    client = app.test_client()

    res = client.get("/")
    assert res.status_code == 200
    html = res.data.decode("utf-8")
    assert 'href="https://parser.example.com/"' in html
    assert "Domain: parser.example.com" in html

    res_privacy = client.get("/privacy")
    assert b"privacy@parser.example.com" in res_privacy.data


def test_parse_txt_and_docx_upload():
    app = create_app()
    client = app.test_client()

    res = client.post(
        "/api/parse",
        data={
            "file": (
                io.BytesIO(
                    (
                        "Rohan Patel\nEmail: rohan@example.com\n"
                        "SKILLS\nPython, scikit-learn, NLTK, spaCy, Pandas, SQL, Cross-Validation\n"
                        "EXPERIENCE\nData Scientist - VectorLabs (2022 - Present)\n- Trained NLP models."
                    ).encode("utf-8")
                ),
                "rohan_resume.txt",
            )
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["classification"]["predicted_domain"] == "Data Science"
    assert "Python" in data["parsed"]["skills"]["all"]

    doc = Document()
    doc.add_paragraph("Maya Chen")
    doc.add_paragraph("Email: maya.chen@example.com")
    doc.add_paragraph("SKILLS")
    doc.add_paragraph("Kubernetes, Terraform, AWS, Docker, Prometheus, Grafana, CI/CD, Linux")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    res_file = client.post(
        "/api/parse",
        data={"file": (buf, "maya_resume.docx")},
        content_type="multipart/form-data",
    )
    assert res_file.status_code == 200
    file_data = res_file.get_json()
    assert file_data["filename"] == "maya_resume.docx"
    assert file_data["classification"]["predicted_domain"] == "DevOps & Cloud"


def test_parse_rejects_missing_file_empty_file_and_bad_extension():
    app = create_app()
    client = app.test_client()

    res_no_file = client.post("/api/parse", json={"text": "Rohan Patel"})
    assert res_no_file.status_code == 400
    assert "file" in res_no_file.get_json()["error"].lower()

    res_empty = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(b""), "empty.txt")},
        content_type="multipart/form-data",
    )
    assert res_empty.status_code == 400

    res_bad = client.post(
        "/api/parse",
        data={"file": (io.BytesIO(b"hello"), "resume.exe")},
        content_type="multipart/form-data",
    )
    assert res_bad.status_code == 400
