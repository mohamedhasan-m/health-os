-- HealthOS AI - 100% Synthetic Demo Seed Data (Zero Real PHI)
-- Password for all demo users: Demo@1234 (BCrypt cost 10)

INSERT INTO roles (id, name, description) VALUES
  ('11111111-1111-1111-1111-111111111101', 'PATIENT', 'Patient portal access'),
  ('11111111-1111-1111-1111-111111111102', 'DOCTOR', 'Clinician verification & consultation workspace'),
  ('11111111-1111-1111-1111-111111111103', 'HEALTH_ADMIN', 'Hospital & follow-up queue administration'),
  ('11111111-1111-1111-1111-111111111104', 'SYS_ADMIN', 'System configuration & audit review');

INSERT INTO hospitals (id, name, city, district, state, facility_type, phone) VALUES
  ('22222222-2222-2222-2222-222222222201', 'HealthOS Teaching Medical Centre (Demo)', 'Chennai', 'Chennai', 'Tamil Nadu', 'TERTIARY', '044-0000-0100');

-- BCrypt hash of "Demo@1234"
INSERT INTO users (id, email, password_hash, full_name, preferred_lang) VALUES
  ('33333333-3333-3333-3333-333333333301', 'ravi.kumar@demo.healthos.local', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', 'Ravi Kumar', 'ta'),
  ('33333333-3333-3333-3333-333333333302', 'dr.ananya@demo.healthos.local', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', 'Dr. Ananya Subramanian', 'en'),
  ('33333333-3333-3333-3333-333333333303', 'admin@demo.healthos.local', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', 'Platform Administrator', 'en');

INSERT INTO user_roles (user_id, role_id) VALUES
  ('33333333-3333-3333-3333-333333333301', '11111111-1111-1111-1111-111111111101'),
  ('33333333-3333-3333-3333-333333333302', '11111111-1111-1111-1111-111111111102'),
  ('33333333-3333-3333-3333-333333333303', '11111111-1111-1111-1111-111111111104');

INSERT INTO patients (id, user_id, health_id, date_of_birth, sex, blood_group, district, state) VALUES
  ('44444444-4444-4444-4444-444444444401', '33333333-3333-3333-3333-333333333301', 'SYN-ABHA-91-0001-2026', '1972-04-15', 'Male', 'O+', 'Chennai', 'Tamil Nadu');

INSERT INTO patient_profiles (patient_id, emergency_contact, chronic_conditions, low_bandwidth_mode) VALUES
  ('44444444-4444-4444-4444-444444444401', 'Synthetic Contact (+91-00000-00001)', '["Type 2 Diabetes Mellitus", "Essential Hypertension"]'::jsonb, FALSE);

INSERT INTO doctors (id, user_id, hospital_id, license_no, specialization) VALUES
  ('55555555-5555-5555-5555-555555555501', '33333333-3333-3333-3333-333333333302', '22222222-2222-2222-2222-222222222201', 'TNMC-SYN-2026-042', 'Internal Medicine');

INSERT INTO medical_records (id, patient_id, summary) VALUES
  ('66666666-6666-6666-6666-666666666601', '44444444-4444-4444-4444-444444444401', 'Synthetic longitudinal EHR for Type 2 Diabetes and Hypertension follow-up.');

INSERT INTO patient_consent_records (patient_id, purpose, status) VALUES
  ('44444444-4444-4444-4444-444444444401', 'MEDITRACE_ANALYSIS', 'GRANTED'),
  ('44444444-4444-4444-4444-444444444401', 'PHARMAGUARD_CHECK', 'GRANTED'),
  ('44444444-4444-4444-4444-444444444401', 'CLINSCRIBE_AUDIO', 'GRANTED'),
  ('44444444-4444-4444-4444-444444444401', 'DOCTOR_ACCESS', 'GRANTED');

INSERT INTO allergies (patient_id, substance, drug_class, reaction, severity) VALUES
  ('44444444-4444-4444-4444-444444444401', 'Penicillin', 'beta-lactam', 'Skin rash / urticaria', 'SEVERE');

INSERT INTO medicines (brand_name, generic_name, active_ingredient, drug_class, rxnorm_code, source_ref) VALUES
  ('Glycomet 500', 'Metformin', 'metformin', 'biguanide', '6809', 'OpenFDA / RxNorm reference'),
  ('Glucophage', 'Metformin', 'metformin', 'biguanide', '6809', 'OpenFDA / RxNorm reference'),
  ('Dolo 650', 'Paracetamol', 'acetaminophen', 'analgesic', '161', 'OpenFDA / RxNorm reference'),
  ('Crocin 500', 'Paracetamol', 'acetaminophen', 'analgesic', '161', 'OpenFDA / RxNorm reference'),
  ('Brufen 400', 'Ibuprofen', 'ibuprofen', 'nsaid', '5640', 'OpenFDA / RxNorm reference'),
  ('Ecosprin 75', 'Aspirin', 'aspirin', 'antiplatelet', '1191', 'OpenFDA / RxNorm reference'),
  ('Amoxil 500', 'Amoxicillin', 'amoxicillin', 'beta-lactam', '723', 'OpenFDA / RxNorm reference'),
  ('Warf 5', 'Warfarin', 'warfarin', 'anticoagulant', '11289', 'OpenFDA / RxNorm reference');

INSERT INTO drug_interactions (ingredient_a, ingredient_b, severity, mechanism_summary, clinical_guidance, source_ref) VALUES
  ('aspirin', 'ibuprofen', 'HIGH', 'Concurrent NSAID use increases gastrointestinal bleeding risk and may blunt antiplatelet cardioprotection.', 'Review necessity and gastroprotection with prescribing clinician.', 'OpenFDA Label / Clinical Reference'),
  ('aspirin', 'warfarin', 'HIGH', 'Additive antithrombotic effect markedly increases major bleeding risk.', 'Requires clinician evaluation and INR monitoring.', 'OpenFDA Label / Clinical Reference'),
  ('ibuprofen', 'warfarin', 'HIGH', 'NSAID-induced GI mucosal injury plus impaired platelet function increases bleeding risk.', 'Avoid unsupervised combination; consult physician.', 'OpenFDA Label / Clinical Reference');

INSERT INTO healthcare_facilities (name, facility_type, district, state, address, languages, emergency_24x7, phone) VALUES
  ('Government General Hospital (RGGGH)', 'Tertiary Public Hospital', 'Chennai', 'Tamil Nadu', 'Park Town, Chennai', 'ta,en', TRUE, '044-25305000'),
  ('Primary Health Centre - Adyar', 'PHC', 'Chennai', 'Tamil Nadu', 'Adyar, Chennai', 'ta,en', FALSE, '044-0000-0201'),
  ('District Government Hospital - Kancheepuram', 'District Hospital', 'Kancheepuram', 'Tamil Nadu', 'Kancheepuram Town', 'ta,en', TRUE, '044-0000-0301');

INSERT INTO medical_observations (patient_id, code, display_name, numeric_value, unit, observed_at, source_module) VALUES
  ('44444444-4444-4444-4444-444444444401', 'HR', 'Heart Rate', 96, 'bpm', NOW() - INTERVAL '2 hours', 'MANUAL'),
  ('44444444-4444-4444-4444-444444444401', 'SBP', 'Systolic Blood Pressure', 148, 'mmHg', NOW() - INTERVAL '2 hours', 'MANUAL'),
  ('44444444-4444-4444-4444-444444444401', 'SPO2', 'Oxygen Saturation', 95, '%', NOW() - INTERVAL '2 hours', 'MANUAL'),
  ('44444444-4444-4444-4444-444444444401', 'RR', 'Respiratory Rate', 20, 'breaths/min', NOW() - INTERVAL '2 hours', 'MANUAL');
