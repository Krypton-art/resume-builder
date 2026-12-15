"""CLI entry point to train and cross-validate the resume domain classifier."""
from __future__ import annotations

import argparse
from pathlib import Path

from resume_parser.classifier import (
    DEFAULT_METRICS_PATH,
    DEFAULT_MODEL_PATH,
    train_and_evaluate,
)

DEFAULT_DATASET_PATH = Path(__file__).resolve().parents[2] / "data" / "resumes_dataset.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate the Resume Domain Classifier.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--model-out", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--metrics-out", type=Path, default=DEFAULT_METRICS_PATH)
    parser.add_argument("--cv-folds", type=int, default=5)
    args = parser.parse_args()

    metrics = train_and_evaluate(
        dataset_path=args.dataset,
        model_path=args.model_out,
        metrics_path=args.metrics_out,
        cv_folds=args.cv_folds,
    )
    print(
        f"Dataset: {metrics['dataset_size']} resumes across {metrics['num_classes']} domains\n"
        f"Selected Model: {metrics['selected_model']}\n"
        f"{metrics['cv_folds']}-Fold CV Accuracy: {metrics['cv_accuracy'] * 100:.2f}%\n"
        f"{metrics['cv_folds']}-Fold Macro F1:  {metrics['cv_macro_f1'] * 100:.2f}%"
    )
    for name, stats in metrics["model_comparison"].items():
        print(
            f"  - {name}: {stats['cv_accuracy_mean'] * 100:.2f}% "
            f"(+/- {stats['cv_accuracy_std'] * 100:.2f}%)"
        )


if __name__ == "__main__":
    main()
