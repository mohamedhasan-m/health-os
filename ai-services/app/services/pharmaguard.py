from difflib import SequenceMatcher
from typing import Dict, List, Tuple
from app.schemas import (
    NormalizedMedOut,
    PharmaGuardRequest,
    PharmaGuardResponse,
    SafetyWarningOut,
)

# Authoritative demo drug normalization table: lowercase key -> (display_brand, active_ingredient, drug_class)
DRUG_DICT: Dict[str, Tuple[str, str, str]] = {
    "glycomet": ("Glycomet 500", "metformin", "biguanide"),
    "glycomet 500": ("Glycomet 500", "metformin", "biguanide"),
    "glucophage": ("Glucophage", "metformin", "biguanide"),
    "metformin": ("Metformin", "metformin", "biguanide"),
    "dolo": ("Dolo 650", "acetaminophen", "analgesic"),
    "dolo 650": ("Dolo 650", "acetaminophen", "analgesic"),
    "crocin": ("Crocin 500", "acetaminophen", "analgesic"),
    "paracetamol": ("Paracetamol", "acetaminophen", "analgesic"),
    "acetaminophen": ("Acetaminophen", "acetaminophen", "analgesic"),
    "brufen": ("Brufen 400", "ibuprofen", "nsaid"),
    "ibuprofen": ("Ibuprofen", "ibuprofen", "nsaid"),
    "ecosprin": ("Ecosprin 75", "aspirin", "antiplatelet"),
    "aspirin": ("Aspirin", "aspirin", "antiplatelet"),
    "amoxil": ("Amoxil 500", "amoxicillin", "beta-lactam"),
    "amoxicillin": ("Amoxicillin", "amoxicillin", "beta-lactam"),
    "warfarin": ("Warfarin", "warfarin", "anticoagulant"),
    "warf 5": ("Warf 5", "warfarin", "anticoagulant"),
}

# Deterministic DDI rule pairs (sorted tuples)
DDI_RULES: Dict[Tuple[str, str], Tuple[str, str, str]] = {
    ("aspirin", "ibuprofen"): (
        "HIGH",
        "Concurrent aspirin and ibuprofen may increase GI bleeding risk and interfere with antiplatelet effect.",
        "OpenFDA Drug Labeling / Clinical Reference",
    ),
    ("aspirin", "warfarin"): (
        "HIGH",
        "Combined antiplatelet and anticoagulant therapy markedly elevates bleeding risk.",
        "OpenFDA Drug Labeling / Clinical Reference",
    ),
    ("ibuprofen", "warfarin"): (
        "HIGH",
        "NSAID plus warfarin substantially increases risk of gastrointestinal bleeding.",
        "OpenFDA Drug Labeling / Clinical Reference",
    ),
}


def normalize_drug(raw: str) -> NormalizedMedOut:
    cleaned = raw.strip().lower()
    best_key = ""
    best_score = 0.0
    for key in DRUG_DICT:
        score = SequenceMatcher(None, cleaned, key).ratio()
        if key in cleaned:
            score = max(score, 0.92)
        if score > best_score:
            best_score = score
            best_key = key

    if best_score >= 0.58 and best_key:
        brand, ingredient, drug_class = DRUG_DICT[best_key]
        return NormalizedMedOut(
            raw_name=raw.strip(),
            matched_brand=brand,
            active_ingredient=ingredient,
            drug_class=drug_class,
            match_score=round(best_score, 2),
        )
    return NormalizedMedOut(
        raw_name=raw.strip(),
        matched_brand=raw.strip(),
        active_ingredient=cleaned,
        drug_class="unclassified",
        match_score=0.0,
    )


def _split_med_tokens(prescription_text: str) -> List[str]:
    lines = []
    for chunk in prescription_text.replace(",", "\n").replace(";", "\n").splitlines():
        token = chunk.strip(" -•\t0123456789.)")
        if token:
            lines.append(token)
    return lines


def check_medication_safety(req: PharmaGuardRequest) -> PharmaGuardResponse:
    new_tokens = _split_med_tokens(req.prescription_text)
    normalized_new = [normalize_drug(t) for t in new_tokens]
    normalized_active = [normalize_drug(t) for t in req.active_medications]
    all_meds = normalized_new + normalized_active

    warnings: List[SafetyWarningOut] = []

    # 1. Duplicate active ingredient detection
    ingredient_counts: Dict[str, List[str]] = {}
    for med in all_meds:
        if med.active_ingredient:
            ingredient_counts.setdefault(med.active_ingredient, []).append(med.matched_brand)
    for ingredient, brands in ingredient_counts.items():
        if len(brands) > 1:
            warnings.append(
                SafetyWarningOut(
                    warning_type="DUPLICATE",
                    severity="CAUTION",
                    message=f"Duplicate active ingredient '{ingredient}' detected across: {', '.join(brands)}.",
                    evidence_ref="Active Ingredient Normalization Engine",
                )
            )

    # 2. Allergy / drug-class conflict detection
    for med in normalized_new:
        for allergy in req.allergies:
            sub = allergy.substance.strip().lower()
            ac = (allergy.drug_class or "").strip().lower()
            class_match = bool(ac and med.drug_class.lower() == ac)
            substance_match = sub in med.active_ingredient.lower() or sub in med.matched_brand.lower()
            penicillin_family = "penicillin" in sub and med.drug_class.lower() == "beta-lactam"
            if class_match or substance_match or penicillin_family:
                warnings.append(
                    SafetyWarningOut(
                        warning_type="ALLERGY",
                        severity="HIGH",
                        message=(
                            f"Potential allergy conflict: {med.matched_brand} ({med.drug_class}) "
                            f"with recorded allergy '{allergy.substance}' ({allergy.severity})."
                        ),
                        evidence_ref="Patient Allergy Record + Drug Class Rule",
                    )
                )

    # 3. Drug-Drug Interaction (DDI) lookup
    ingredients = sorted({m.active_ingredient for m in all_meds if m.active_ingredient})
    for i in range(len(ingredients)):
        for j in range(i + 1, len(ingredients)):
            pair = (ingredients[i], ingredients[j])
            if pair in DDI_RULES:
                sev, msg, ref = DDI_RULES[pair]
                warnings.append(
                    SafetyWarningOut(
                        warning_type="INTERACTION",
                        severity=sev,
                        message=f"{pair[0].title()} + {pair[1].title()}: {msg}",
                        evidence_ref=ref,
                    )
                )

    return PharmaGuardResponse(
        model_name="pharmaguard-rules-engine",
        model_version="1.0.0-mvp",
        review_status="PENDING_REVIEW",
        normalized_medications=normalized_new,
        warnings=warnings,
        disclaimer=(
            "Decision-support warnings only. Do NOT prescribe, modify doses, or discontinue "
            "medications without verification by a qualified clinician or pharmacist."
        ),
    )
