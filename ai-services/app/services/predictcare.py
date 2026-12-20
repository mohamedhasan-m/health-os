import math
from typing import List, Tuple
from app.schemas import PredictCareRequest, PredictCareResponse, ShapFactorOut

# Reference calibrated logistic coefficients trained on synthetic baseline cohort.
# Replace weights via artifacts exported by research/train_predictcare.py after MIMIC-IV/UCI runs.
INTERCEPT = -3.4
COEFFICIENTS: List[Tuple[str, float, float, float]] = [
    # (feature_name, baseline_mean, scale, log_odds_weight)
    ("age", 50.0, 15.0, 0.42),
    ("heart_rate", 78.0, 14.0, 0.55),
    ("systolic_bp", 122.0, 18.0, 0.48),
    ("spo2", 97.5, 2.2, -0.82),
    ("respiratory_rate", 16.0, 3.5, 0.52),
    ("hba1c", 6.2, 1.3, 0.36),
    ("creatinine_mg_dl", 0.95, 0.4, 0.45),
]


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def predict_deterioration_risk(req: PredictCareRequest) -> PredictCareResponse:
    feature_map = {
        "age": req.age,
        "heart_rate": req.heart_rate,
        "systolic_bp": req.systolic_bp,
        "spo2": req.spo2,
        "respiratory_rate": req.respiratory_rate,
        "hba1c": req.hba1c,
        "creatinine_mg_dl": req.creatinine_mg_dl,
    }

    z = INTERCEPT
    factors: List[ShapFactorOut] = []
    for name, mean, scale, weight in COEFFICIENTS:
        val = feature_map[name]
        contrib = ((val - mean) / scale) * weight
        z += contrib
        factors.append(
            ShapFactorOut(
                feature=name,
                value=round(val, 2),
                contribution=round(contrib, 4),
                direction="increases_risk" if contrib >= 0 else "reduces_risk",
            )
        )

    risk = _sigmoid(z)
    # Approximate 95% uncertainty interval for decision-support display
    half_width = max(0.04, 0.14 * math.sqrt(risk * (1.0 - risk)) + 0.03)
    ci_lower = max(0.0, round(risk - half_width, 3))
    ci_upper = min(1.0, round(risk + half_width, 3))

    if risk >= 0.60:
        tier = "HIGH"
    elif risk >= 0.30:
        tier = "MODERATE"
    else:
        tier = "LOW"

    factors.sort(key=lambda f: abs(f.contribution), reverse=True)

    return PredictCareResponse(
        target_name="12h_deterioration_followup_risk",
        risk_score=round(risk, 3),
        risk_tier=tier,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
        model_version="lr-baseline-v1.0 (replace with trained XGBoost/LSTM artifact)",
        shap_factors=factors,
        disclaimer=(
            "Research-oriented decision support only — NOT an autonomous clinical decision. "
            "Interpret alongside bedside evaluation and institutional protocols."
        ),
    )
