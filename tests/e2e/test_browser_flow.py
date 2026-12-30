"""Browser E2E: parser -> builder handoff, undo, bullet add, duplicate draft.

Runs under Playwright when available (CI e2e job); skipped otherwise.
"""
from __future__ import annotations

import threading

import pytest

pytest.importorskip("playwright.sync_api")

from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402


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


def test_parser_to_builder_handoff_undo_bullet_and_duplicate(base_url, browser):
    page = browser.new_page()
    page.goto(f"{base_url}/")
    page.locator('[data-sample="ds"]').click()
    page.locator("#submitBtn").click()
    page.wait_for_selector("#openInBuilder", state="visible", timeout=30000)
    page.click("#openInBuilder")
    page.wait_for_url("**/builder")

    name_input = page.locator('[data-path="contact.name"]')
    assert name_input.input_value() == "Ananya Sharma"
    assert page.locator('[data-path="summary"]').input_value().startswith("Machine")

    page.fill('[data-path="contact.name"]', "Changed Name")
    page.click('[data-action="undo"]')
    assert name_input.input_value() == "Ananya Sharma"

    bullets = page.locator('#editor [data-path^="experience.0.bullets."]')
    assert bullets.count() == 2
    page.click('[data-add-bullet="experience.0"]')
    assert bullets.count() == 3

    page.click('[data-action="draft-duplicate"]')
    options = page.locator("#draft-select option").all_text_contents()
    assert any("copy" in text for text in options)
    assert name_input.input_value() == "Ananya Sharma"

    page.click('[data-action="roast"]')
    page.wait_for_selector("#roast-panel .roast-item", timeout=10000)
    assert page.locator("#roast-panel .roast-item").count() > 0
    assert "heat" in page.locator("#roast-panel").inner_text().lower()
    page.close()
