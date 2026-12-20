# HealthOS AI — Unified Intelligent Healthcare Intelligence Ecosystem

A modular, research-oriented full-stack healthcare intelligence platform unifying five interconnected AI subsystems over one canonical patient record, consent ledger, HL7 FHIR R4 interoperability layer, and clinician-in-the-loop (HITL) verification workflow.

> **Clinical Safety Notice:** All data seeded in this repository is 100% synthetic (zero real PHI). All AI outputs start as `DRAFT` / `PENDING_REVIEW` decision-support signals. The platform does not autonomously diagnose conditions, prescribe medication, or change dosages.

## Subsystems Included

1. **MediTrace AI** — Lab report extraction, deterministic unit normalization (`g/L → g/dL`, `mmol/L → mg/dL`), cross-document inconsistency checks, longitudinal trend tracking, and doctor verification.
2. **RuralCare AI** — English and Tamil multilingual retrieval-augmented guidance (RAG) with source citations, red-flag emergency escalation, low-bandwidth mode, Chennai/Tamil Nadu facility discovery, and referral summary generation.
3. **PharmaGuard AI** — Prescription parsing, fuzzy drug-to-active-ingredient normalization, duplicate therapy detection, allergy conflict checks, drug–drug interaction (DDI) warnings, and evidence references.
4. **PredictCare AI** — Patient-level ML deterioration/follow-up risk estimation with uncertainty intervals, feature attribution explanations, and a reproducible training/evaluation pipeline (`research/train_predictcare.py`).
5. **ClinScribe AI** — Consent-gated consultation transcription hooks, multilingual clinical entity extraction, structured draft SOAP note generation, clinician editing/approval, and HL7 FHIR R4 Bundle export.

## Repository Layout

```text
healthos-ai/
├── docker-compose.yml              # Full stack: Postgres+pgvector, MinIO, AI, Backend, Frontend, Nginx
├── .env.example                    # Environment variables template (never commit real secrets)
├── infra/
│   ├── nginx/nginx.conf            # Reverse proxy with TLS-ready headers & rate limiting
│   └── postgres/init-extensions.sql
├── backend/                        # Java 21 + Spring Boot 3.3 Core Backend
│   └── src/main/resources/db/migration/
│       ├── V1__init_schema.sql     # 24 normalized tables + indexes
│       └── V2__seed_demo_data.sql  # Synthetic demo patient, meds, DDIs, EN/TA KB, facilities
├── ai-services/                    # Python 3.11 + FastAPI AI Services (5 routers + unit tests)
├── frontend/                       # React + TypeScript + Vite + Tailwind CSS
└── research/
    └── train_predictcare.py        # Leakage-free GroupShuffleSplit benchmark script
```

## Quick Start (Docker Compose)

1. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
2. Start the entire ecosystem:
   ```bash
   docker compose up --build
   ```
3. Access points:
   - Unified Frontend (via Nginx): `http://localhost`
   - Spring Boot API + Swagger UI: `http://localhost:8080/swagger-ui.html`
   - FastAPI AI Services OpenAPI: `http://localhost:8000/docs` (internal network in prod)
   - MinIO Console: `http://localhost:9001`

## Local Development Without Docker (AI Tests)

```bash
cd ai-services
python3 -m pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload --port 8000
```

## Running the PredictCare Research Benchmark

```bash
python3 research/train_predictcare.py
```

## Synthetic Demo Credentials

All accounts are seeded for testing via `V2__seed_demo_data.sql`:
- **Patient:** `ravi.kumar@demo.healthos.local` / `Demo@1234`
- **Doctor:** `dr.ananya@demo.healthos.local` / `Demo@1234`
- **SysAdmin:** `admin@demo.healthos.local` / `Demo@1234`

## Security & Privacy Design

- Role-Based Access Control (`PATIENT`, `DOCTOR`, `HEALTH_ADMIN`, `SYS_ADMIN`) + JWT Bearer authentication.
- Purpose-scoped patient consent ledger (`MEDITRACE_ANALYSIS`, `PHARMAGUARD_CHECK`, `CLINSCRIBE_AUDIO`, `RESEARCH_ANALYTICS`) with revocation support.
- Append-only `audit_logs` tracking logins, uploads, AI analyses, consent updates, and clinician verifications.
- Internal service authentication (`X-Internal-Token`) isolating FastAPI AI workers from direct public access.
