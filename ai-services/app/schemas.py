from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------- MediTrace AI ----------
class LabParameterOut(BaseModel):
    canonical_code: str
    parameter_name: str
    raw_value: str
    raw_unit: str
    normalized_value: Optional[float]
    normalized_unit: str
    reference_range: str
    flag: str
    source_span: str


class MediTraceRequest(BaseModel):
    patient_id: str
    document_id: Optional[str] = None
    report_text: str = Field(..., min_length=5)
    report_date: Optional[str] = None
    previous_labs: List[Dict[str, Any]] = Field(default_factory=list)


class MediTraceResponse(BaseModel):
    model_name: str
    model_version: str
    review_status: str = "PENDING_REVIEW"
    parameters: List[LabParameterOut]
    inconsistencies: List[str]
    summary: str
    confidence: float


# ---------- RuralCare AI ----------
class RuralCareRequest(BaseModel):
    query: str = Field(..., min_length=2)
    preferred_lang: str = "auto"  # en | ta | auto
    district: str = "Chennai"
    low_bandwidth: bool = False


class CitationOut(BaseModel):
    source_name: str
    topic: str
    excerpt: str
    score: float


class RuralCareResponse(BaseModel):
    detected_lang: str
    answer: str
    citations: List[CitationOut]
    red_flag_alert: bool
    safety_disclaimer: str
    referral_summary: str


# ---------- PharmaGuard AI ----------
class AllergyIn(BaseModel):
    substance: str
    drug_class: Optional[str] = None
    severity: str = "MODERATE"


class PharmaGuardRequest(BaseModel):
    patient_id: str
    prescription_text: str = Field(..., min_length=2)
    active_medications: List[str] = Field(default_factory=list)
    allergies: List[AllergyIn] = Field(default_factory=list)


class NormalizedMedOut(BaseModel):
    raw_name: str
    matched_brand: str
    active_ingredient: str
    drug_class: str
    match_score: float


class SafetyWarningOut(BaseModel):
    warning_type: str  # DUPLICATE | ALLERGY | INTERACTION
    severity: str      # INFO | CAUTION | HIGH
    message: str
    evidence_ref: str
    requires_doctor_verification: bool = True


class PharmaGuardResponse(BaseModel):
    model_name: str
    model_version: str
    review_status: str = "PENDING_REVIEW"
    normalized_medications: List[NormalizedMedOut]
    warnings: List[SafetyWarningOut]
    disclaimer: str


# ---------- PredictCare AI ----------
class PredictCareRequest(BaseModel):
    patient_id: str
    age: float = 54.0
    heart_rate: float = 92.0
    systolic_bp: float = 142.0
    spo2: float = 96.0
    respiratory_rate: float = 19.0
    hba1c: float = 7.4
    creatinine_mg_dl: float = 1.2


class ShapFactorOut(BaseModel):
    feature: str
    value: float
    contribution: float
    direction: str


class PredictCareResponse(BaseModel):
    target_name: str
    risk_score: float
    risk_tier: str
    ci_lower: float
    ci_upper: float
    model_version: str
    shap_factors: List[ShapFactorOut]
    disclaimer: str


# ---------- ClinScribe AI ----------
class ClinScribeRequest(BaseModel):
    patient_id: str
    consultation_id: str
    language: str = "en"
    transcript_text: str = Field(..., min_length=5)
    consent_verified: bool = False


class SoapNoteOut(BaseModel):
    subjective: str
    objective: str
    assessment: str
    plan: str


class ClinScribeResponse(BaseModel):
    status: str = "DRAFT"
    detected_language: str
    extracted_symptoms: List[str]
    extracted_medications: List[str]
    soap_note: SoapNoteOut
    fhir_bundle: Dict[str, Any]
    disclaimer: str
