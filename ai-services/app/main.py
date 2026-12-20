from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.schemas import (
    ClinScribeRequest,
    ClinScribeResponse,
    MediTraceRequest,
    MediTraceResponse,
    PharmaGuardRequest,
    PharmaGuardResponse,
    PredictCareRequest,
    PredictCareResponse,
    RuralCareRequest,
    RuralCareResponse,
)
from app.services.clinscribe import structure_consultation
from app.services.meditrace import analyze_lab_report
from app.services.pharmaguard import check_medication_safety
from app.services.predictcare import predict_deterioration_risk
from app.services.ruralcare import answer_ruralcare_query

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Unified FastAPI AI subsystem layer for HealthOS AI.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def verify_internal_token(x_internal_token: str = Header(default="")) -> None:
    if x_internal_token != settings.INTERNAL_AI_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing internal service token",
        )


@app.get("/health")
def health_check():
    return {"status": "UP", "service": settings.APP_NAME, "version": settings.VERSION}


@app.post(
    "/internal/v1/meditrace/analyze",
    response_model=MediTraceResponse,
    dependencies=[Depends(verify_internal_token)],
)
def meditrace_analyze(req: MediTraceRequest):
    return analyze_lab_report(req)


@app.post(
    "/internal/v1/ruralcare/rag",
    response_model=RuralCareResponse,
    dependencies=[Depends(verify_internal_token)],
)
def ruralcare_rag(req: RuralCareRequest):
    return answer_ruralcare_query(req)


@app.post(
    "/internal/v1/pharmaguard/check",
    response_model=PharmaGuardResponse,
    dependencies=[Depends(verify_internal_token)],
)
def pharmaguard_check(req: PharmaGuardRequest):
    return check_medication_safety(req)


@app.post(
    "/internal/v1/predictcare/score",
    response_model=PredictCareResponse,
    dependencies=[Depends(verify_internal_token)],
)
def predictcare_score(req: PredictCareRequest):
    return predict_deterioration_risk(req)


@app.post(
    "/internal/v1/clinscribe/structure",
    response_model=ClinScribeResponse,
    dependencies=[Depends(verify_internal_token)],
)
def clinscribe_structure(req: ClinScribeRequest):
    try:
        return structure_consultation(req)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
