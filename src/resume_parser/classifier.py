"""Feature engineering, scikit-learn model training, cross-validation, and domain prediction."""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from resume_parser.nlp_pipeline import SKILL_TAXONOMY, preprocess_text

DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "resume_classifier.joblib"
DEFAULT_METRICS_PATH = Path(__file__).resolve().parents[2] / "models" / "evaluation_metrics.json"


class ResumeFeatureTransformer(BaseEstimator, TransformerMixin):
    """Engineer domain-skill counts and normalized skill-share features."""

    def fit(self, X, y=None):
        return self

    def transform(self, X) -> np.ndarray:
        rows: list[list[float]] = []
        for text in X:
            lower = str(text).lower()
            cat_counts: list[float] = []
            for skills in SKILL_TAXONOMY.values():
                count = sum(
                    1
                    for sk in skills
                    if re.search(r"(?<![a-z0-9])" + re.escape(sk.lower()) + r"(?![a-z0-9])", lower)
                )
                cat_counts.append(float(count))

            total_skills = max(1.0, sum(cat_counts))
            cat_ratios = [c / total_skills for c in cat_counts]
            rows.append([*cat_counts, *cat_ratios])
        return np.asarray(rows, dtype=np.float64)


def build_feature_union() -> FeatureUnion:
    """Combine NLTK-preprocessed TF-IDF n-grams with engineered resume features."""
    return FeatureUnion(
        transformer_list=[
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=preprocess_text,
                    ngram_range=(1, 2),
                    max_features=3000,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
            (
                "engineered",
                Pipeline([
                    ("extract", ResumeFeatureTransformer()),
                    ("scale", StandardScaler()),
                ]),
            ),
        ]
    )


def _candidate_pipelines() -> dict[str, Pipeline]:
    return {
        "logistic_regression": Pipeline([
            ("features", build_feature_union()),
            ("clf", LogisticRegression(max_iter=1000, C=2.0, random_state=42)),
        ]),
        "linear_svc_calibrated": Pipeline([
            ("features", build_feature_union()),
            (
                "clf",
                CalibratedClassifierCV(
                    LinearSVC(C=1.0, random_state=42),
                    cv=3,
                ),
            ),
        ]),
        "random_forest": Pipeline([
            ("features", build_feature_union()),
            ("clf", RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)),
        ]),
    }


def train_and_evaluate(
    dataset_path: str | Path,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    metrics_path: str | Path = DEFAULT_METRICS_PATH,
    cv_folds: int = 5,
) -> dict[str, Any]:
    """Train candidate classifiers with Stratified K-Fold CV and save the best pipeline."""
    df = pd.read_csv(dataset_path)
    X = df["text"].astype(str).tolist()
    y = df["category"].astype(str).tolist()

    skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
    candidates = _candidate_pipelines()

    comparison: dict[str, dict[str, float]] = {}
    best_name = ""
    best_score = -1.0
    best_pipeline: Pipeline | None = None

    for name, pipe in candidates.items():
        scores = cross_val_score(pipe, X, y, cv=skf, scoring="accuracy")
        mean_acc = float(scores.mean())
        std_acc = float(scores.std())
        comparison[name] = {
            "cv_accuracy_mean": round(mean_acc, 4),
            "cv_accuracy_std": round(std_acc, 4),
        }
        if mean_acc > best_score:
            best_score = mean_acc
            best_name = name
            best_pipeline = pipe

    assert best_pipeline is not None
    oof_preds = cross_val_predict(best_pipeline, X, y, cv=skf)
    overall_acc = float(accuracy_score(y, oof_preds))
    macro_f1 = float(f1_score(y, oof_preds, average="macro"))
    report = classification_report(y, oof_preds, output_dict=True)

    # Fit best pipeline on full dataset for inference
    best_pipeline.fit(X, y)

    model_out = Path(model_path)
    model_out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, model_out)

    metrics = {
        "dataset_size": len(df),
        "num_classes": int(df["category"].nunique()),
        "classes": sorted(df["category"].unique().tolist()),
        "cv_folds": cv_folds,
        "selected_model": best_name,
        "cv_accuracy": round(overall_acc, 4),
        "cv_macro_f1": round(macro_f1, 4),
        "model_comparison": comparison,
        "classification_report": report,
    }
    metrics_out = Path(metrics_path)
    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    metrics_out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


class ResumeDomainClassifier:
    """Wrapper around a trained scikit-learn resume classification pipeline.

    Loading is lazy: an existing model file is loaded eagerly, but training a
    missing model is deferred to the first prediction so app startup stays
    fast (see ``/api/health`` for readiness).
    """

    def __init__(
        self,
        model_path: str | Path = DEFAULT_MODEL_PATH,
        metrics_path: str | Path = DEFAULT_METRICS_PATH,
        dataset_path: str | Path | None = None,
    ):
        self.model_path = Path(model_path)
        self.metrics_path = Path(metrics_path)
        if dataset_path is None:
            dataset_path = self.model_path.resolve().parents[2] / "data" / "resumes_dataset.csv"
        self.dataset_path = Path(dataset_path)
        self._lock = threading.Lock()
        self.pipeline: Pipeline | None = None
        if self.model_path.exists():
            try:
                self.pipeline = joblib.load(self.model_path)
            except Exception:
                self.pipeline = None

    def is_ready(self) -> bool:
        """Return True when a trained pipeline is loaded in memory."""
        return self.pipeline is not None

    def _ensure_loaded(self) -> bool:
        if self.pipeline is not None:
            return True
        with self._lock:
            if self.pipeline is not None:
                return True
            if self.model_path.exists():
                try:
                    self.pipeline = joblib.load(self.model_path)
                    return True
                except Exception:
                    pass
            if self.dataset_path.exists():
                try:
                    train_and_evaluate(
                        dataset_path=self.dataset_path,
                        model_path=self.model_path,
                        metrics_path=self.metrics_path,
                    )
                    self.pipeline = joblib.load(self.model_path)
                    return True
                except Exception:
                    return False
            return False

    def predict(self, text: str) -> dict[str, Any]:
        """Predict job domain and return sorted probability scores."""
        if not self._ensure_loaded() or self.pipeline is None:
            return {"predicted_domain": "Unknown", "confidence": 0.0, "probabilities": []}
        probs = self.pipeline.predict_proba([text])[0]
        classes = [str(c) for c in self.pipeline.classes_]
        ranked = sorted(
            (
                {"domain": cls, "confidence": round(float(prob), 4)}
                for cls, prob in zip(classes, probs)
            ),
            key=lambda item: item["confidence"],
            reverse=True,
        )
        return {
            "predicted_domain": ranked[0]["domain"],
            "confidence": ranked[0]["confidence"],
            "probabilities": ranked,
        }
