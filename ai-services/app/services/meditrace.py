import re
from typing import Dict, List, Optional, Tuple
from app.schemas import LabParameterOut, MediTraceRequest, MediTraceResponse

# Canonical lab parameter dictionary: code -> (display, canonical_unit, low_ref, high_ref, aliases)
LAB_CATALOG: Dict[str, Tuple[str, str, float, float, List[str]]] = {
    "HBA1C": ("HbA1c", "%", 4.0, 5.6, ["hba1c", "a1c", "glycated haemoglobin", "glycated hemoglobin"]),
    "FPG": ("Fasting Plasma Glucose", "mg/dL", 70.0, 99.0, ["fasting glucose", "fbs", "fpg", "fasting blood sugar"]),
    "HB": ("Hemoglobin", "g/dL", 12.0, 17.0, ["hemoglobin", "haemoglobin", "hb", "hgb"]),
    "CREAT": ("Creatinine", "mg/dL", 0.6, 1.3, ["creatinine", "serum creatinine"]),
    "EGFR": ("eGFR", "mL/min/1.73m2", 60.0, 120.0, ["egfr"]),
    "CHOL": ("Total Cholesterol", "mg/dL", 125.0, 200.0, ["total cholesterol", "cholesterol"]),
    "LDL": ("LDL Cholesterol", "mg/dL", 0.0, 100.0, ["ldl", "ldl cholesterol"]),
    "SBP": ("Systolic Blood Pressure", "mmHg", 90.0, 120.0, ["systolic bp", "sbp"]),
    "K": ("Potassium", "mmol/L", 3.5, 5.1, ["potassium", "serum potassium"]),
}


def normalize_unit(code: str, value: float, raw_unit: str) -> Tuple[float, str]:
    u = (raw_unit or "").strip().lower().replace(" ", "")
    if code == "HB" and u in ("g/l", "gm/l"):
        return round(value / 10.0, 2), "g/dL"
    if code == "FPG" and u in ("mmol/l",):
        return round(value * 18.0182, 1), "mg/dL"
    if code == "CREAT" and u in ("umol/l", "µmol/l", "mmol/l"):
        factor = 88.4 if "mol/l" in u and u.startswith("m") is False else 0.0884
        if u in ("umol/l", "µmol/l"):
            return round(value / 88.4, 2), "mg/dL"
        return round(value * 11.312, 2), "mg/dL"
    if code in ("CHOL", "LDL") and u == "mmol/l":
        return round(value * 38.67, 1), "mg/dL"
    return round(value, 2), LAB_CATALOG[code][1]


def classify_flag(code: str, value: float) -> str:
    _, _, low, high, _ = LAB_CATALOG[code]
    if value < low * 0.7 or value > high * 1.5:
        return "CRITICAL"
    if value < low:
        return "LOW"
    if value > high:
        return "HIGH"
    return "NORMAL"


def extract_parameters(text: str) -> List[LabParameterOut]:
    found: List[LabParameterOut] = []
    seen = set()
    for line in text.splitlines():
        clean = line.strip()
        if not clean:
            continue
        low_line = clean.lower()
        for code, (display, canon_unit, low_ref, high_ref, aliases) in LAB_CATALOG.items():
            if code in seen:
                continue
            for alias in aliases:
                pattern = rf"\b{re.escape(alias)}\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*([a-zA-Zµ/%0-9\.]*)"
                m = re.search(pattern, low_line)
                if m:
                    raw_val = m.group(1)
                    raw_unit = m.group(2) or canon_unit
                    num_val = float(raw_val)
                    norm_val, norm_unit = normalize_unit(code, num_val, raw_unit)
                    flag = classify_flag(code, norm_val)
                    found.append(
                        LabParameterOut(
                            canonical_code=code,
                            parameter_name=display,
                            raw_value=raw_val,
                            raw_unit=raw_unit,
                            normalized_value=norm_val,
                            normalized_unit=norm_unit,
                            reference_range=f"{low_ref}-{high_ref} {canon_unit}",
                            flag=flag,
                            source_span=clean[:180],
                        )
                    )
                    seen.add(code)
                    break
    return found


def detect_inconsistencies(
    current: List[LabParameterOut], previous_labs: List[dict]
) -> List[str]:
    notes: List[str] = []
    prev_map: Dict[str, float] = {}
    for row in previous_labs:
        code = str(row.get("canonical_code", "")).upper()
        val = row.get("normalized_value")
        if code and val is not None:
            try:
                prev_map[code] = float(val)
            except (TypeError, ValueError):
                continue

    for param in current:
        prev = prev_map.get(param.canonical_code)
        if prev is None or param.normalized_value is None or prev == 0:
            continue
        pct_change = ((param.normalized_value - prev) / prev) * 100.0
        if abs(pct_change) >= 25.0:
            direction = "increased" if pct_change > 0 else "decreased"
            notes.append(
                f"{param.parameter_name} {direction} by {abs(pct_change):.1f}% "
                f"(from {prev} to {param.normalized_value} {param.normalized_unit}); verify unit & sampling context."
            )
    return notes


def analyze_lab_report(req: MediTraceRequest) -> MediTraceResponse:
    params = extract_parameters(req.report_text)
    inconsistencies = detect_inconsistencies(params, req.previous_labs)

    abnormal = [p for p in params if p.flag in ("LOW", "HIGH", "CRITICAL")]
    if not params:
        summary = (
            "No recognized structured laboratory parameters found in the provided text. "
            "Upload a clearer printed report or enter values manually for doctor review."
        )
        confidence = 0.25
    else:
        abn_text = (
            ", ".join(f"{p.parameter_name} ({p.normalized_value} {p.normalized_unit}, {p.flag})" for p in abnormal)
            if abnormal
            else "none flagged outside reference ranges"
        )
        summary = (
            f"Extracted and normalized {len(params)} laboratory parameter(s). "
            f"Out-of-range findings requiring clinician review: {abn_text}."
        )
        confidence = min(0.95, 0.72 + 0.04 * len(params))

    return MediTraceResponse(
        model_name="meditrace-ner-normalizer",
        model_version="1.0.0-mvp",
        review_status="PENDING_REVIEW",
        parameters=params,
        inconsistencies=inconsistencies,
        summary=summary,
        confidence=round(confidence, 2),
    )
