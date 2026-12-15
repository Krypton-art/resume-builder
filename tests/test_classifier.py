"""Tests for dataset size, cross-validation accuracy, and domain prediction."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from resume_parser.classifier import (
    DEFAULT_METRICS_PATH,
    DEFAULT_MODEL_PATH,
    ResumeDomainClassifier,
)

ROOT = Path(__file__).resolve().parents[1]


def test_dataset_has_over_200_resumes():
    df = pd.read_csv(ROOT / "data" / "resumes_dataset.csv")
    assert len(df) >= 200
    assert df["category"].nunique() == 6


def test_cv_metrics_meet_target_accuracy():
    metrics = json.loads(DEFAULT_METRICS_PATH.read_text(encoding="utf-8"))
    assert metrics["dataset_size"] >= 200
    assert metrics["cv_folds"] == 5
    assert metrics["cv_accuracy"] >= 0.85


def test_classifier_predicts_expected_domains():
    clf = ResumeDomainClassifier(DEFAULT_MODEL_PATH)

    ds_pred = clf.predict(
        "Data Scientist with 4 years in Python, scikit-learn, PyTorch, NLTK, spaCy, "
        "feature engineering, cross-validation, Pandas, and NLP classification."
    )
    assert ds_pred["predicted_domain"] == "Data Science"
    assert ds_pred["confidence"] > 0.4

    swe_pred = clf.predict(
        "Backend Software Engineer proficient in Java, Go, TypeScript, Spring Boot, "
        "REST APIs, GraphQL, PostgreSQL, Redis, microservices, and unit testing."
    )
    assert swe_pred["predicted_domain"] == "Software Engineering"
    assert swe_pred["confidence"] > 0.4
