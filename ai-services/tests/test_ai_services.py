import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.schemas import (
    AllergyIn,
    ClinScribeRequest,
    MediTraceRequest,
    PharmaGuardRequest,
    PredictCareRequest,
    RuralCareRequest,
)
from app.services.clinscribe import structure_consultation
from app.services.meditrace import analyze_lab_report
from app.services.pharmaguard import check_medication_safety
from app.services.predictcare import predict_deterioration_risk
from app.services.ruralcare import answer_ruralcare_query


class TestHealthOsAiServices(unittest.TestCase):
    def test_meditrace_unit_normalization_and_inconsistency(self):
        req = MediTraceRequest(
            patient_id="p-1",
            report_text="HbA1c: 8.1 %\nHemoglobin: 115 g/L\nFasting Glucose: 8.0 mmol/L\nCreatinine: 1.5 mg/dL",
            previous_labs=[{"canonical_code": "HBA1C", "normalized_value": 6.0}],
        )
        res = analyze_lab_report(req)
        by_code = {p.canonical_code: p for p in res.parameters}
        self.assertEqual(res.review_status, "PENDING_REVIEW")
        self.assertAlmostEqual(by_code["HB"].normalized_value, 11.5, places=1)
        self.assertEqual(by_code["HB"].normalized_unit, "g/dL")
        self.assertAlmostEqual(by_code["FPG"].normalized_value, 144.1, places=1)
        self.assertEqual(by_code["HBA1C"].flag, "HIGH")
        self.assertTrue(len(res.inconsistencies) >= 1)

    def test_ruralcare_tamil_and_red_flag(self):
        ta_req = RuralCareRequest(
            query="சர்க்கரை நோய் HbA1c பரிசோதனை எப்போது செய்ய வேண்டும்?",
            preferred_lang="auto",
            district="Chennai",
        )
        ta_res = answer_ruralcare_query(ta_req)
        self.assertEqual(ta_res.detected_lang, "ta")
        self.assertFalse(ta_res.red_flag_alert)
        self.assertTrue(len(ta_res.citations) >= 1)

        red_req = RuralCareRequest(
            query="I have severe chest pain and difficulty breathing",
            district="Chennai",
        )
        red_res = answer_ruralcare_query(red_req)
        self.assertTrue(red_res.red_flag_alert)
        self.assertIn("108", red_res.answer)

    def test_pharmaguard_duplicate_allergy_and_ddi(self):
        req = PharmaGuardRequest(
            patient_id="p-1",
            prescription_text="Dolo 650, Brufen 400, Amoxil 500",
            active_medications=["Crocin 500", "Ecosprin 75"],
            allergies=[AllergyIn(substance="Penicillin", drug_class="beta-lactam", severity="SEVERE")],
        )
        res = check_medication_safety(req)
        warning_types = {w.warning_type for w in res.warnings}
        self.assertIn("DUPLICATE", warning_types)
        self.assertIn("ALLERGY", warning_types)
        self.assertIn("INTERACTION", warning_types)

    def test_predictcare_risk_and_uncertainty(self):
        low = predict_deterioration_risk(
            PredictCareRequest(
                patient_id="p-low", age=32, heart_rate=70, systolic_bp=115,
                spo2=99, respiratory_rate=14, hba1c=5.2, creatinine_mg_dl=0.8
            )
        )
        high = predict_deterioration_risk(
            PredictCareRequest(
                patient_id="p-high", age=74, heart_rate=118, systolic_bp=170,
                spo2=89, respiratory_rate=27, hba1c=9.8, creatinine_mg_dl=2.1
            )
        )
        self.assertLess(low.risk_score, high.risk_score)
        self.assertEqual(high.risk_tier, "HIGH")
        self.assertTrue(0.0 <= high.ci_lower <= high.risk_score <= high.ci_upper <= 1.0)
        self.assertEqual(len(high.shap_factors), 7)

    def test_clinscribe_requires_consent_and_builds_fhir(self):
        with self.assertRaises(ValueError):
            structure_consultation(
                ClinScribeRequest(
                    patient_id="p-1",
                    consultation_id="c-1",
                    transcript_text="Patient has fever and cough, BP 140/90.",
                    consent_verified=False,
                )
            )
        ok = structure_consultation(
            ClinScribeRequest(
                patient_id="p-1",
                consultation_id="c-1",
                transcript_text="Patient reports fever and cough for 3 days. BP 140/90. Suggest paracetamol.",
                consent_verified=True,
            )
        )
        self.assertEqual(ok.status, "DRAFT")
        self.assertEqual(ok.fhir_bundle["resourceType"], "Bundle")
        self.assertIn("fever", ok.extracted_symptoms)
        self.assertIn("paracetamol", ok.extracted_medications)


if __name__ == "__main__":
    unittest.main()
