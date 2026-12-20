import re
from datetime import datetime, timezone
from typing import Any, Dict, List
from app.schemas import ClinScribeRequest, ClinScribeResponse, SoapNoteOut
from app.services.ruralcare import detect_language

SYMPTOM_LEXICON = [
    "fever", "cough", "fatigue", "headache", "chest pain", "dizziness",
    "shortness of breath", "polyuria", "blurred vision", "pain", "swelling",
    "காய்ச்சல்", "இருமல்", "தலைவலி", "மயக்கம்", "வலி", "சோர்வு",
]

MED_HINTS = [
    "metformin", "glycomet", "paracetamol", "dolo", "ibuprofen",
    "aspirin", "ecosprin", "amoxicillin", "warfarin", "amlodipine", "losartan",
]


def _extract_matches(text: str, terms: List[str]) -> List[str]:
    low = text.lower()
    return [t for t in terms if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", low)]


def build_fhir_bundle(
    req: ClinScribeRequest, soap: SoapNoteOut, symptoms: List[str], meds: List[str]
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    entries: List[Dict[str, Any]] = [
        {
            "resource": {
                "resourceType": "Patient",
                "id": req.patient_id,
            }
        },
        {
            "resource": {
                "resourceType": "Encounter",
                "id": req.consultation_id,
                "status": "in-progress",
                "subject": {"reference": f"Patient/{req.patient_id}"},
                "period": {"start": now_iso},
            }
        },
        {
            "resource": {
                "resourceType": "Composition",
                "status": "preliminary",
                "type": {"text": "SOAP Clinical Consultation Note (DRAFT)"},
                "subject": {"reference": f"Patient/{req.patient_id}"},
                "encounter": {"reference": f"Encounter/{req.consultation_id}"},
                "date": now_iso,
                "section": [
                    {"title": "Subjective", "text": {"status": "generated", "div": soap.subjective}},
                    {"title": "Objective", "text": {"status": "generated", "div": soap.objective}},
                    {"title": "Assessment", "text": {"status": "generated", "div": soap.assessment}},
                    {"title": "Plan", "text": {"status": "generated", "div": soap.plan}},
                ],
            }
        },
    ]

    for idx, sym in enumerate(symptoms, start=1):
        entries.append(
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": f"cond-{idx}",
                    "verificationStatus": {"text": "unconfirmed"},
                    "code": {"text": sym},
                    "subject": {"reference": f"Patient/{req.patient_id}"},
                }
            }
        )

    for idx, med in enumerate(meds, start=1):
        entries.append(
            {
                "resource": {
                    "resourceType": "MedicationRequest",
                    "id": f"medreq-{idx}",
                    "status": "draft",
                    "intent": "proposal",
                    "medicationCodeableConcept": {"text": med},
                    "subject": {"reference": f"Patient/{req.patient_id}"},
                }
            }
        )

    return {
        "resourceType": "Bundle",
        "type": "document",
        "timestamp": now_iso,
        "entry": entries,
    }


def structure_consultation(req: ClinScribeRequest) -> ClinScribeResponse:
    if not req.consent_verified:
        raise ValueError("CLINSCRIBE_AUDIO consent must be verified before processing consultation text/audio.")

    lang = detect_language(req.transcript_text, req.language)
    symptoms = _extract_matches(req.transcript_text, SYMPTOM_LEXICON)
    meds = _extract_matches(req.transcript_text, MED_HINTS)

    bp_match = re.search(r"(\d{2,3}\s*/\s*\d{2,3})", req.transcript_text)
    objective = (
        f"Recorded vitals mention: BP {bp_match.group(1)} mmHg. Verify against bedside device."
        if bp_match
        else "No structured vitals detected in transcript; clinician to confirm examination findings."
    )

    soap = SoapNoteOut(
        subjective=req.transcript_text.strip(),
        objective=objective,
        assessment=(
            f"Reported symptom entities (draft, unconfirmed): {', '.join(symptoms)}."
            if symptoms
            else "Symptom extraction pending clinician review."
        ),
        plan=(
            f"Draft medication mentions routed to PharmaGuard for reconciliation: {', '.join(meds)}."
            if meds
            else "Clinician to enter confirmed diagnostic and follow-up plan."
        ),
    )

    bundle = build_fhir_bundle(req, soap, symptoms, meds)

    return ClinScribeResponse(
        status="DRAFT",
        detected_language=lang,
        extracted_symptoms=symptoms,
        extracted_medications=meds,
        soap_note=soap,
        fhir_bundle=bundle,
        disclaimer="DRAFT clinical documentation — requires doctor review and approval before entering authoritative EHR.",
    )
