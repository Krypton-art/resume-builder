"""Tests for the local load-test script."""
from __future__ import annotations

import importlib.util
from pathlib import Path

from app import create_app

ROOT = Path(__file__).resolve().parents[1]


def _load_script():
    path = ROOT / "scripts" / "load_test.py"
    assert path.exists(), "scripts/load_test.py is missing"
    spec = importlib.util.spec_from_file_location("load_test_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_load_against_health_endpoint():
    module = _load_script()
    result = module.run_load(create_app(), endpoint="health", requests=12, concurrency=4)
    assert result["total"] == 12
    assert result["errors"] == 0
    assert result["ok"] == 12
    assert result["p95_ms"] >= 0
    assert result["rps"] > 0


def test_run_load_against_review_endpoint_with_body():
    module = _load_script()
    result = module.run_load(create_app(), endpoint="review", requests=6, concurrency=3)
    assert result["total"] == 6
    assert result["errors"] == 0
    assert "p95_ms" in module.format_summary(result)
