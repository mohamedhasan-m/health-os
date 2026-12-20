package com.healthos.api;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.healthos.ai.AiOrchestratorClient;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1")
public class HealthOsApiController {
    private final JdbcTemplate jdbc;
    private final AiOrchestratorClient ai;
    private final ObjectMapper mapper = new ObjectMapper();

    public HealthOsApiController(JdbcTemplate jdbc, AiOrchestratorClient ai) {
        this.jdbc = jdbc;
        this.ai = ai;
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of("status", "UP", "service", "healthos-backend");
    }

    // ---------- Consent Ledger ----------
    @GetMapping("/consents/{patientId}")
    public List<Map<String, Object>> listConsents(@PathVariable UUID patientId) {
        return jdbc.queryForList(
                "SELECT id, purpose, status, granted_at, revoked_at FROM patient_consent_records WHERE patient_id = ? ORDER BY granted_at DESC",
                patientId
        );
    }

    @PostMapping("/consents/{id}/revoke")
    public ResponseEntity<?> revokeConsent(@PathVariable UUID id, Authentication auth) {
        jdbc.update(
                "UPDATE patient_consent_records SET status = 'REVOKED', revoked_at = NOW() WHERE id = ?",
                id
        );
        audit(auth, "CONSENT_REVOKED", "CONSENT", id.toString(), Map.of());
        return ResponseEntity.ok(Map.of("id", id, "status", "REVOKED"));
    }

    // ---------- MediTrace AI ----------
    @PostMapping("/meditrace/analyze")
    public Map<String, Object> meditraceAnalyze(@RequestBody Map<String, Object> body, Authentication auth) throws Exception {
        UUID patientId = UUID.fromString(String.valueOf(body.get("patient_id")));
        requireConsent(patientId, "MEDITRACE_ANALYSIS");
        Map<String, Object> result = ai.postInternal("/internal/v1/meditrace/analyze", body);
        UUID aiId = persistAiResult(patientId, "MEDITRACE", "meditrace-ner-normalizer", "1.0.0-mvp", result, "PENDING_REVIEW");
        audit(auth, "MEDITRACE_ANALYZE", "AI_ANALYSIS", aiId.toString(), Map.of("patientId", patientId.toString()));
        return Map.of("analysisId", aiId, "result", result);
    }

    @PostMapping("/ai-results/{id}/verify")
    @PreAuthorize("hasRole('DOCTOR')")
    public Map<String, Object> verifyAiResult(@PathVariable UUID id, Authentication auth) {
        jdbc.update(
                "UPDATE ai_analysis_results SET review_status = 'VERIFIED', reviewed_at = NOW() WHERE id = ?",
                id
        );
        audit(auth, "AI_RESULT_VERIFIED", "AI_ANALYSIS", id.toString(), Map.of());
        return Map.of("analysisId", id, "reviewStatus", "VERIFIED");
    }

    // ---------- RuralCare AI ----------
    @PostMapping("/ruralcare/query")
    public Map<String, Object> ruralCareQuery(@RequestBody Map<String, Object> body, Authentication auth) {
        Map<String, Object> result = ai.postInternal("/internal/v1/ruralcare/rag", body);
        audit(auth, "RURALCARE_QUERY", "RURALCARE", "session", Map.of("lang", String.valueOf(result.get("detected_lang"))));
        return result;
    }

    @GetMapping("/ruralcare/facilities")
    public List<Map<String, Object>> facilities(@RequestParam(required = false) String district) {
        if (district != null && !district.isBlank()) {
            return jdbc.queryForList(
                    "SELECT id, name, facility_type, district, state, address, languages, emergency_24x7, phone FROM healthcare_facilities WHERE LOWER(district) = LOWER(?)",
                    district
            );
        }
        return jdbc.queryForList(
                "SELECT id, name, facility_type, district, state, address, languages, emergency_24x7, phone FROM healthcare_facilities"
        );
    }

    // ---------- PharmaGuard AI ----------
    @PostMapping("/pharmaguard/check")
    public Map<String, Object> pharmaGuardCheck(@RequestBody Map<String, Object> body, Authentication auth) throws Exception {
        UUID patientId = UUID.fromString(String.valueOf(body.get("patient_id")));
        requireConsent(patientId, "PHARMAGUARD_CHECK");
        Map<String, Object> result = ai.postInternal("/internal/v1/pharmaguard/check", body);
        UUID aiId = persistAiResult(patientId, "PHARMAGUARD", "pharmaguard-rules-engine", "1.0.0-mvp", result, "PENDING_REVIEW");
        audit(auth, "PHARMAGUARD_CHECK", "AI_ANALYSIS", aiId.toString(), Map.of("patientId", patientId.toString()));
        return Map.of("analysisId", aiId, "result", result);
    }

    // ---------- PredictCare AI ----------
    @PostMapping("/predictcare/assess")
    @PreAuthorize("hasAnyRole('DOCTOR','HEALTH_ADMIN','SYS_ADMIN')")
    public Map<String, Object> predictCareAssess(@RequestBody Map<String, Object> body, Authentication auth) throws Exception {
        UUID patientId = UUID.fromString(String.valueOf(body.get("patient_id")));
        Map<String, Object> result = ai.postInternal("/internal/v1/predictcare/score", body);
        jdbc.update(
                "INSERT INTO prediction_records (patient_id, target_name, risk_score, risk_tier, ci_lower, ci_upper, model_version, shap_factors) " +
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?::jsonb)",
                patientId,
                String.valueOf(result.get("target_name")),
                result.get("risk_score"),
                String.valueOf(result.get("risk_tier")),
                result.get("ci_lower"),
                result.get("ci_upper"),
                String.valueOf(result.get("model_version")),
                mapper.writeValueAsString(result.get("shap_factors"))
        );
        audit(auth, "PREDICTCARE_ASSESS", "PREDICTION", patientId.toString(), Map.of("tier", String.valueOf(result.get("risk_tier"))));
        return result;
    }

    // ---------- ClinScribe AI ----------
    @PostMapping("/clinscribe/structure")
    @PreAuthorize("hasRole('DOCTOR')")
    public Map<String, Object> clinScribeStructure(@RequestBody Map<String, Object> body, Authentication auth) throws Exception {
        UUID patientId = UUID.fromString(String.valueOf(body.get("patient_id")));
        requireConsent(patientId, "CLINSCRIBE_AUDIO");
        body.put("consent_verified", true);
        Map<String, Object> result = ai.postInternal("/internal/v1/clinscribe/structure", body);
        UUID aiId = persistAiResult(patientId, "CLINSCRIBE", "clinscribe-soap-fhir", "1.0.0-mvp", result, "PENDING_REVIEW");
        audit(auth, "CLINSCRIBE_DRAFT", "CLINICAL_NOTE", aiId.toString(), Map.of("patientId", patientId.toString()));
        return Map.of("analysisId", aiId, "result", result);
    }

    // ---------- Admin Audit Logs ----------
    @GetMapping("/admin/audit-logs")
    @PreAuthorize("hasAnyRole('SYS_ADMIN','HEALTH_ADMIN')")
    public List<Map<String, Object>> auditLogs() {
        return jdbc.queryForList(
                "SELECT id, actor_user_id, actor_role, action, resource_type, resource_id, created_at FROM audit_logs ORDER BY created_at DESC LIMIT 100"
        );
    }

    private void requireConsent(UUID patientId, String purpose) {
        Integer count = jdbc.queryForObject(
                "SELECT COUNT(*) FROM patient_consent_records WHERE patient_id = ? AND purpose = ? AND status = 'GRANTED'",
                Integer.class, patientId, purpose
        );
        if (count == null || count == 0) {
            throw new IllegalStateException("Active patient consent required for purpose: " + purpose);
        }
    }

    private UUID persistAiResult(UUID patientId, String module, String model, String version, Map<String, Object> payload, String status) throws Exception {
        UUID id = UUID.randomUUID();
        jdbc.update(
                "INSERT INTO ai_analysis_results (id, patient_id, module_name, model_name, model_version, payload, review_status) " +
                        "VALUES (?, ?, ?, ?, ?, ?::jsonb, ?)",
                id, patientId, module, model, version, mapper.writeValueAsString(payload), status
        );
        return id;
    }

    private void audit(Authentication auth, String action, String resType, String resId, Map<String, Object> details) {
        try {
            UUID actorId = auth != null ? UUID.fromString(auth.getName()) : null;
            String role = auth != null && !auth.getAuthorities().isEmpty()
                    ? auth.getAuthorities().iterator().next().getAuthority()
                    : "ANONYMOUS";
            jdbc.update(
                    "INSERT INTO audit_logs (actor_user_id, actor_role, action, resource_type, resource_id, details) VALUES (?, ?, ?, ?, ?, ?::jsonb)",
                    actorId, role, action, resType, resId, mapper.writeValueAsString(details)
            );
        } catch (Exception ignored) {
            // Do not break user flow on non-critical serialization issues
        }
    }
}
