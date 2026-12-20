"""
PredictCare AI - Reproducible, Leakage-Free Benchmark Pipeline.

Demonstrates patient-level GroupShuffleSplit (zero patient overlap across train/test)
with scikit-learn Pipelines comparing Logistic Regression (baseline) vs. Random Forest.
Replace `generate_synthetic_cohort()` with your de-identified MIMIC-IV / eICU / UCI loader.
"""
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "age", "heart_rate", "systolic_bp", "spo2",
    "respiratory_rate", "hba1c", "creatinine_mg_dl",
]


def generate_synthetic_cohort(n_patients: int = 400, obs_per_patient: int = 3, seed: int = 42):
    rng = np.random.default_rng(seed)
    n = n_patients * obs_per_patient
    patient_ids = np.repeat(np.arange(n_patients), obs_per_patient)

    age = np.repeat(rng.normal(54, 15, n_patients), obs_per_patient).clip(18, 95)
    hr = rng.normal(82, 16, n).clip(45, 160)
    sbp = rng.normal(128, 22, n).clip(75, 220)
    spo2 = rng.normal(96.5, 2.8, n).clip(80, 100)
    rr = rng.normal(17.5, 4.2, n).clip(10, 38)
    hba1c = rng.normal(6.6, 1.5, n).clip(4.2, 13.0)
    creat = rng.lognormal(0.0, 0.38, n).clip(0.5, 5.0)

    X = np.column_stack([age, hr, sbp, spo2, rr, hba1c, creat])
    logit = (
        -3.5
        + 0.42 * (age - 50) / 15
        + 0.58 * (hr - 78) / 14
        + 0.45 * (sbp - 122) / 18
        - 0.85 * (spo2 - 97.5) / 2.2
        + 0.55 * (rr - 16) / 3.5
        + 0.35 * (hba1c - 6.2) / 1.3
        + 0.48 * (creat - 0.95) / 0.4
        + rng.normal(0, 0.65, n)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    y = (rng.random(n) < prob).astype(int)
    return X, y, patient_ids


def evaluate(name: str, model: Pipeline, X_train, y_train, X_test, y_test):
    model.fit(X_train, y_train)
    probs = model.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    return {
        "model": name,
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "auroc": round(float(roc_auc_score(y_test, probs)), 4),
        "auprc": round(float(average_precision_score(y_test, probs)), 4),
        "brier": round(float(brier_score_loss(y_test, probs)), 4),
    }


def main():
    X, y, groups = generate_synthetic_cohort()
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups))
    assert set(groups[train_idx]).isdisjoint(set(groups[test_idx])), "Patient leakage detected!"

    models = [
        (
            "LogisticRegression_Baseline",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]),
        ),
        (
            "RandomForest",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42)),
            ]),
        ),
    ]

    results = [
        evaluate(name, pipe, X[train_idx], y[train_idx], X[test_idx], y[test_idx])
        for name, pipe in models
    ]

    output = {
        "dataset": "synthetic_demo_cohort_400_patients",
        "split": "patient_level_GroupShuffleSplit_75_25",
        "n_train_rows": int(len(train_idx)),
        "n_test_rows": int(len(test_idx)),
        "positive_rate_test": round(float(y[test_idx].mean()), 4),
        "results": results,
    }
    out_path = Path(__file__).parent / "predictcare_benchmark.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
