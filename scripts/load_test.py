"""Small stdlib load test for the local Resume Parser API.

Examples:
    python scripts/load_test.py --endpoint health --requests 100 --concurrency 10
    python scripts/load_test.py --url http://127.0.0.1:5000 --endpoint review

By default it runs in-process against a fresh app (no server required).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

ENDPOINTS = {
    "health": ("GET", "/api/health", None),
    "taxonomy": ("GET", "/api/taxonomy", None),
    "review": (
        "POST",
        "/api/review",
        {
            "document": {
                "version": 1,
                "contact": {"name": "Load Test", "email": "load@example.com"},
                "summary": "Python engineer",
                "skills": [{"category": "Languages", "items": ["Python", "SQL"]}],
            },
            "jobDescription": "Python SQL backend engineer",
        },
    ),
    "parse": ("POST", "/api/parse", {"text": "Load Test\nEngineer\nEmail: load@example.com"}),
}


def _endpoint_spec(endpoint: str) -> tuple[str, str, dict | None]:
    if endpoint not in ENDPOINTS:
        raise ValueError(f"Unknown endpoint: {endpoint}")
    return ENDPOINTS[endpoint]


def _percentile(sorted_values: list[float], fraction: float) -> float:
    if not sorted_values:
        return 0.0
    index = min(len(sorted_values) - 1, max(0, math.ceil(fraction * len(sorted_values)) - 1))
    return sorted_values[index]


def _summarize(latencies_ms: list[float], ok: int, errors: int, duration_s: float) -> dict:
    ordered = sorted(latencies_ms)
    duration = max(duration_s, 1e-9)
    return {
        "total": len(latencies_ms),
        "ok": ok,
        "errors": errors,
        "mean_ms": round(sum(ordered) / len(ordered), 2) if ordered else 0.0,
        "p50_ms": round(_percentile(ordered, 0.50), 2),
        "p95_ms": round(_percentile(ordered, 0.95), 2),
        "max_ms": round(ordered[-1], 2) if ordered else 0.0,
        "duration_s": round(duration_s, 3),
        "rps": round(len(ordered) / duration, 2),
    }


def run_load(app, endpoint: str = "health", requests: int = 50, concurrency: int = 5) -> dict:
    """Run requests against an in-process Flask app and return latency stats."""
    method, path, body = _endpoint_spec(endpoint)
    if requests < 1 or concurrency < 1:
        raise ValueError("requests and concurrency must be positive")

    def one() -> tuple[bool, float]:
        client = app.test_client()
        started = time.perf_counter()
        try:
            if method == "POST":
                res = client.post(path, json=body)
            else:
                res = client.get(path)
            return res.status_code == 200, (time.perf_counter() - started) * 1000
        except Exception:  # noqa: BLE001 - load test counts any failure
            return False, (time.perf_counter() - started) * 1000

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        outcomes = list(pool.map(lambda _: one(), range(requests)))
    duration = time.perf_counter() - started

    latencies = [latency for _, latency in outcomes]
    ok = sum(1 for success, _ in outcomes if success)
    return _summarize(latencies, ok, len(outcomes) - ok, duration)


def run_load_url(
    url: str, endpoint: str = "health", requests: int = 50, concurrency: int = 5
) -> dict:
    """Run requests against a live HTTP server and return latency stats."""
    method, path, body = _endpoint_spec(endpoint)
    target = url.rstrip("/") + path

    def one() -> tuple[bool, float]:
        started = time.perf_counter()
        try:
            data = None
            headers = {}
            if body is not None:
                data = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            req = urllib.request.Request(target, data=data, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
                ok = resp.status == 200
            return ok, (time.perf_counter() - started) * 1000
        except Exception:  # noqa: BLE001
            return False, (time.perf_counter() - started) * 1000

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        outcomes = list(pool.map(lambda _: one(), range(requests)))
    duration = time.perf_counter() - started

    latencies = [latency for _, latency in outcomes]
    ok = sum(1 for success, _ in outcomes if success)
    return _summarize(latencies, ok, len(outcomes) - ok, duration)


def format_summary(result: dict) -> str:
    return (
        f"requests={result['total']} ok={result['ok']} errors={result['errors']} "
        f"rps={result['rps']} mean={result['mean_ms']}ms p50_ms={result['p50_ms']} "
        f"p95_ms={result['p95_ms']} max_ms={result['max_ms']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Live server base URL (omit for in-process mode)")
    parser.add_argument("--endpoint", choices=sorted(ENDPOINTS), default="health")
    parser.add_argument("--requests", type=int, default=50)
    parser.add_argument("--concurrency", type=int, default=5)
    args = parser.parse_args(argv)

    if args.url:
        result = run_load_url(args.url, args.endpoint, args.requests, args.concurrency)
    else:
        from app import create_app

        result = run_load(create_app(), args.endpoint, args.requests, args.concurrency)
    print(format_summary(result))
    return 0 if result["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
