"""Browser E2E: resume upload -> edit/roast options, undo, bullet add, duplicate draft.

Runs under Playwright when available (CI e2e job); skipped otherwise.
"""
from __future__ import annotations

import threading

import pytest

pytest.importorskip("playwright.sync_api")

from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402

UPLOAD_RESUME = """Ananya Sharma
Senior Data Scientist | Bengaluru, India
Email: ananya.sharma@example.com | Phone: +1-555-312-8842
LinkedIn: linkedin.com/in/ananya-sharma-21 | GitHub: github.com/ananyasharma

SUMMARY
Machine Learning and NLP engineer with 5+ years building predictive models and text extraction pipelines using Python, scikit-learn, NLTK, and spaCy.

SKILLS
Python, scikit-learn, NLTK, spaCy, Pandas, NumPy, PyTorch, SQL, Flask, Docker, Feature Engineering, Cross-Validation, NLP

EXPERIENCE
Data Scientist | NovaFin Analytics (2022 - Present)
- Trained multi-class resume and document classifiers using scikit-learn with 5-fold cross-validation.
- Built spaCy NER and NLTK preprocessing pipelines deployed via Flask microservices.

EDUCATION
M.S. in Data Science, Indian Institute of Technology Delhi (2020) | GPA: 3.88/4.0
"""


@pytest.fixture(scope="module")
def base_url():
    server = make_server("127.0.0.1", 0, create_app())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        handle = pw.chromium.launch()
        yield handle
        handle.close()


def test_upload_to_builder_edit_roast_undo_bullet_and_duplicate(base_url, browser):
    page = browser.new_page()
    page.goto(f"{base_url}/")

    assert page.locator("#resumeText").count() == 0
    assert page.locator("#start-screen").is_visible()
    assert page.locator("#upload-panel").is_visible()
    assert not page.locator("#continue-draft").is_visible()
    assert not page.locator("#builder-workspace").is_visible()
    assert page.locator('[data-action="dismiss-import"]').count() == 0
    page.locator("#resume-upload").set_input_files({
        "name": "ananya_resume.txt",
        "mimeType": "text/plain",
        "buffer": UPLOAD_RESUME.encode("utf-8"),
    })
    page.wait_for_selector("#import-banner", state="visible", timeout=30000)
    assert page.locator('[data-action="edit-import"]').is_visible()
    assert page.locator('[data-action="roast-import"]').is_visible()
    assert not page.locator("#builder-workspace").is_visible()
    assert page.locator('[data-action="dismiss-import"]').count() == 0

    page.click('[data-action="edit-import"]')
    assert page.locator("#builder-workspace").is_visible()
    assert page.locator("#import-banner").is_visible()
    assert page.locator('[data-action="edit-import"]').is_visible()
    assert page.locator('[data-action="roast-import"]').is_visible()
    name_input = page.locator('[data-path="contact.name"]')
    assert name_input.input_value() == "Ananya Sharma"
    assert name_input.evaluate("el => el === document.activeElement")
    assert page.locator('[data-path="summary"]').input_value().startswith("Machine")

    page.fill('[data-path="contact.name"]', "Changed Name")
    page.click('[data-action="undo"]')
    assert name_input.input_value() == "Ananya Sharma"

    bullets = page.locator('#editor [data-path^="experience.0.bullets."]')
    assert bullets.count() == 2
    page.click('[data-add-bullet="experience.0"]')
    assert bullets.count() == 3

    page.click('[data-action="roast-import"]')
    page.wait_for_selector("#roast-panel .roast-item", timeout=10000)
    assert page.locator("#roast-panel .roast-item").count() > 0
    assert "heat" in page.locator("#roast-panel").inner_text().lower()
    assert page.locator("#import-banner").is_visible()
    assert page.locator('[data-action="roast-import"]').is_visible()

    page.click('[data-action="draft-duplicate"]')
    options = page.locator("#draft-select option").all_text_contents()
    assert any("copy" in text for text in options)
    assert name_input.input_value() == "Ananya Sharma"
    page.close()
