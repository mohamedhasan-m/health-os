-- HealthOS AI - Canonical Normalized Schema (PostgreSQL 16 + pgvector + pg_trgm)
-- All clinical entities enforce UUID primary keys, strict foreign keys, and HITL verification status.

CREATE TABLE roles (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(32) UNIQUE NOT NULL CHECK (name IN ('PATIENT', 'DOCTOR', 'HEALTH_ADMIN', 'SYS_ADMIN')),
    description VARCHAR(255)
);

CREATE TABLE hospitals (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(200) NOT NULL,
    city        VARCHAR(100) NOT NULL,
    district    VARCHAR(100) NOT NULL,
    state       VARCHAR(100) NOT NULL DEFAULT 'Tamil Nadu',
    facility_type VARCHAR(64) NOT NULL DEFAULT 'TERTIARY',
    phone       VARCHAR(32),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email         VARCHAR(180) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(160) NOT NULL,
    preferred_lang VARCHAR(8) NOT NULL DEFAULT 'en' CHECK (preferred_lang IN ('en', 'ta')),
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_roles (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE patients (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    health_id   VARCHAR(64) UNIQUE NOT NULL, -- Synthetic ABHA-style ID
    date_of_birth DATE,
    sex         VARCHAR(16),
    blood_group VARCHAR(8),
    district    VARCHAR(100) DEFAULT 'Chennai',
    state       VARCHAR(100) DEFAULT 'Tamil Nadu',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE patient_profiles (
    patient_id           UUID PRIMARY KEY REFERENCES patients(id) ON DELETE CASCADE,
    emergency_contact    VARCHAR(120),
    chronic_conditions   JSONB NOT NULL DEFAULT '[]'::jsonb,
    low_bandwidth_mode   BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE doctors (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id       UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hospital_id   UUID REFERENCES hospitals(id),
    license_no    VARCHAR(64) UNIQUE NOT NULL,
    specialization VARCHAR(120) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE patient_consent_records (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id  UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    purpose     VARCHAR(64) NOT NULL CHECK (purpose IN ('MEDITRACE_ANALYSIS', 'PHARMAGUARD_CHECK', 'CLINSCRIBE_AUDIO', 'RESEARCH_ANALYTICS', 'DOCTOR_ACCESS')),
    status      VARCHAR(16) NOT NULL CHECK (status IN ('GRANTED', 'REVOKED')),
    granted_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at  TIMESTAMPTZ,
    expires_at  TIMESTAMPTZ
);

CREATE INDEX idx_consent_patient_purpose ON patient_consent_records(patient_id, purpose, status);

CREATE TABLE access_permissions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id      UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    grantee_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scope           VARCHAR(64) NOT NULL,
    expires_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (patient_id, grantee_user_id, scope)
);

CREATE TABLE medical_records (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id  UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    summary     TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE medical_documents (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    record_id    UUID NOT NULL REFERENCES medical_records(id) ON DELETE CASCADE,
    patient_id   UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    filename     VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    storage_key  VARCHAR(512) NOT NULL,
    doc_type     VARCHAR(40) NOT NULL CHECK (doc_type IN ('LAB_REPORT', 'PRESCRIPTION', 'CONSULTATION_AUDIO', 'REFERRAL', 'OTHER')),
    uploaded_by  UUID REFERENCES users(id),
    uploaded_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE laboratory_reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id     UUID REFERENCES medical_documents(id) ON DELETE SET NULL,
    patient_id      UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    report_date     DATE NOT NULL,
    lab_name        VARCHAR(200),
    review_status   VARCHAR(20) NOT NULL DEFAULT 'DRAFT' CHECK (review_status IN ('DRAFT', 'VERIFIED', 'REJECTED')),
    verified_by     UUID REFERENCES doctors(id),
    verified_at     TIMESTAMPTZ,
    summary_text    TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE laboratory_parameters (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lab_report_id       UUID NOT NULL REFERENCES laboratory_reports(id) ON DELETE CASCADE,
    patient_id          UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    canonical_code      VARCHAR(64) NOT NULL,
    parameter_name      VARCHAR(120) NOT NULL,
    raw_value           VARCHAR(64),
    raw_unit            VARCHAR(32),
    normalized_value    NUMERIC(12, 4),
    normalized_unit     VARCHAR(32),
    reference_range     VARCHAR(64),
    flag                VARCHAR(16) CHECK (flag IN ('NORMAL', 'LOW', 'HIGH', 'CRITICAL', 'UNKNOWN')),
    source_span         VARCHAR(255),
    observed_at         TIMESTAMPTZ NOT NULL,
    review_status       VARCHAR(20) NOT NULL DEFAULT 'DRAFT' CHECK (review_status IN ('DRAFT', 'VERIFIED', 'REJECTED'))
);

CREATE INDEX idx_lab_params_timeline ON laboratory_parameters(patient_id, canonical_code, observed_at DESC);

CREATE TABLE medical_observations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id      UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    code            VARCHAR(64) NOT NULL,
    display_name    VARCHAR(120) NOT NULL,
    numeric_value   NUMERIC(12, 4) NOT NULL,
    unit            VARCHAR(32) NOT NULL,
    observed_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_module   VARCHAR(32) NOT NULL DEFAULT 'MANUAL'
);

CREATE INDEX idx_observations_patient ON medical_observations(patient_id, code, observed_at DESC);

CREATE TABLE medicines (
    id                 UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    brand_name         VARCHAR(180) NOT NULL,
    generic_name       VARCHAR(180) NOT NULL,
    active_ingredient  VARCHAR(180) NOT NULL,
    drug_class         VARCHAR(120) NOT NULL,
    rxnorm_code        VARCHAR(32),
    source_ref         VARCHAR(255)
);

CREATE INDEX idx_medicines_brand_trgm ON medicines USING gin (brand_name gin_trgm_ops);
CREATE INDEX idx_medicines_generic_trgm ON medicines USING gin (generic_name gin_trgm_ops);

CREATE TABLE drug_interactions (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ingredient_a        VARCHAR(180) NOT NULL,
    ingredient_b        VARCHAR(180) NOT NULL,
    severity            VARCHAR(16) NOT NULL CHECK (severity IN ('INFO', 'CAUTION', 'HIGH')),
    mechanism_summary   TEXT NOT NULL,
    clinical_guidance   TEXT NOT NULL,
    source_ref          VARCHAR(255) NOT NULL,
    UNIQUE (ingredient_a, ingredient_b)
);

CREATE TABLE allergies (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id  UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    substance   VARCHAR(180) NOT NULL,
    drug_class  VARCHAR(120),
    reaction    VARCHAR(255),
    severity    VARCHAR(16) NOT NULL CHECK (severity IN ('MILD', 'MODERATE', 'SEVERE')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE consultations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id      UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id       UUID REFERENCES doctors(id),
    language        VARCHAR(16) NOT NULL DEFAULT 'en',
    consent_id      UUID REFERENCES patient_consent_records(id),
    transcript_text TEXT,
    status          VARCHAR(20) NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'DRAFT_READY', 'COMPLETED')),
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at        TIMESTAMPTZ
);

CREATE TABLE clinical_notes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    consultation_id UUID NOT NULL REFERENCES consultations(id) ON DELETE CASCADE,
    patient_id      UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    subjective      TEXT,
    objective       TEXT,
    assessment      TEXT,
    plan            TEXT,
    fhir_bundle     JSONB,
    status          VARCHAR(20) NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'APPROVED')),
    approved_by     UUID REFERENCES doctors(id),
    approved_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE prescriptions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id      UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id       UUID REFERENCES doctors(id),
    consultation_id UUID REFERENCES consultations(id),
    status          VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('DRAFT', 'ACTIVE', 'STOPPED')),
    prescribed_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE prescription_items (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    prescription_id   UUID NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    medicine_id       UUID REFERENCES medicines(id),
    raw_name          VARCHAR(180) NOT NULL,
    active_ingredient VARCHAR(180),
    dosage            VARCHAR(64),
    frequency         VARCHAR(64),
    duration_days     INTEGER
);

CREATE TABLE follow_up_appointments (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id    UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id     UUID REFERENCES doctors(id),
    priority      VARCHAR(16) NOT NULL DEFAULT 'ROUTINE' CHECK (priority IN ('ROUTINE', 'ELEVATED', 'HIGH')),
    reason        TEXT,
    scheduled_at  TIMESTAMPTZ NOT NULL,
    status        VARCHAR(20) NOT NULL DEFAULT 'SCHEDULED' CHECK (status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED'))
);

CREATE TABLE ai_analysis_results (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id          UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    module_name         VARCHAR(32) NOT NULL CHECK (module_name IN ('MEDITRACE', 'RURALCARE', 'PHARMAGUARD', 'PREDICTCARE', 'CLINSCRIBE')),
    source_document_id  UUID REFERENCES medical_documents(id),
    model_name          VARCHAR(120) NOT NULL,
    model_version       VARCHAR(64) NOT NULL,
    confidence          NUMERIC(5, 4),
    payload             JSONB NOT NULL,
    review_status       VARCHAR(20) NOT NULL DEFAULT 'PENDING_REVIEW' CHECK (review_status IN ('PENDING_REVIEW', 'VERIFIED', 'REJECTED', 'INFO_ONLY')),
    reviewed_by         UUID REFERENCES doctors(id),
    reviewed_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_ai_results_queue ON ai_analysis_results(module_name, review_status, created_at DESC);

CREATE TABLE prediction_records (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id          UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    target_name         VARCHAR(120) NOT NULL,
    risk_score          NUMERIC(5, 4) NOT NULL,
    risk_tier           VARCHAR(16) NOT NULL CHECK (risk_tier IN ('LOW', 'MODERATE', 'HIGH')),
    ci_lower            NUMERIC(5, 4),
    ci_upper            NUMERIC(5, 4),
    model_version       VARCHAR(64) NOT NULL,
    shap_factors        JSONB NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE healthcare_facilities (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name          VARCHAR(200) NOT NULL,
    facility_type VARCHAR(64) NOT NULL,
    district      VARCHAR(100) NOT NULL,
    state         VARCHAR(100) NOT NULL DEFAULT 'Tamil Nadu',
    address       TEXT,
    languages     VARCHAR(64) DEFAULT 'ta,en',
    emergency_24x7 BOOLEAN NOT NULL DEFAULT FALSE,
    phone         VARCHAR(32)
);

CREATE TABLE kb_chunks (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lang        VARCHAR(8) NOT NULL CHECK (lang IN ('en', 'ta')),
    topic       VARCHAR(120) NOT NULL,
    content     TEXT NOT NULL,
    source_name VARCHAR(200) NOT NULL,
    source_url  VARCHAR(255),
    embedding   vector(384)
);

CREATE TABLE audit_logs (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    actor_user_id UUID REFERENCES users(id),
    actor_role    VARCHAR(32),
    action        VARCHAR(80) NOT NULL,
    resource_type VARCHAR(64) NOT NULL,
    resource_id   VARCHAR(128),
    details       JSONB,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_time ON audit_logs(created_at DESC);
