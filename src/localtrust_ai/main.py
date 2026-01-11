"""
MAIN API ENTRYPOINT
This file defines the FastAPI application and its routes.

Key concepts:
1.  **FastAPI**: A modern, fast (high-performance) web framework for building APIs with Python.
    It automatically generates interactive API documentation (Swipe/ReDoc).
2.  **Dependency Injection**: We use `Depends(...)` to handle database sessions and security checks cleanly.
3.  **Model Registry**: Endpoints to upload and version control machine learning models.
4.  **Inference Engine**: An endpoint to run those models on new data.
5.  **Audit Ledger**: An immutable log of every decision made, traceable and verifiable.
"""

from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import json
import time

from .db import Base, engine, get_db
from .config import settings
from .security import require_api_key
from .schemas import (
    RegisterModelResponse, InferenceRequest, InferenceResponse, AuditListResponse, AuditItem
)
from .models import AuditEvent
from .services.model_registry import register_model, load_latest_model, run_inference
from .services.audit_service import write_audit_event
from .explain.explainers import explain

# Create database tables if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.1.0")

@app.get("/health")
def health():
    """
    Health check endpoint.
    Used by monitoring tools (like K8s readiness probes) to check if the service is up.
    """
    return {"ok": True, "ts": datetime.utcnow().isoformat()}

@app.post("/models/register", response_model=RegisterModelResponse, dependencies=[Depends(require_api_key)])
async def api_register_model(
    db: Session = Depends(get_db),
    name: str = Form(...),
    version: str = Form(...),
    task: str = Form("predict"),
    framework: str = Form("sklearn"),
    feature_schema_json: str = Form(...),
    artifact: UploadFile = File(...),
):
    """
    REGISTERS A NEW MACHINE LEARNING MODEL.

    This is the "Deployment" phase.
    1.  Receives the model file (binary artifact, e.g., a pickle/joblib file).
    2.  Receives metadata: name, version, expected input schema (JSON).
    3.  Validates the size and schema.
    4.  Saves the model binary into the database (as BLOB).
    5.  Calculates a SHA256 hash of the artifact to guarantee integrity.

    Why this matters:
    We stop treating models as "files on a laptop". They become immutable, versioned assets
    known to the system.
    """
    data = await artifact.read()
    if len(data) > settings.max_model_bytes:
        raise HTTPException(status_code=413, detail="Model file too large")

    try:
        # validate schema json
        _ = json.loads(feature_schema_json)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid feature_schema_json")

    sha = register_model(
        db=db,
        name=name,
        version=version,
        task=task,
        framework=framework,
        feature_schema_json=feature_schema_json,
        artifact_bytes=data
    )
    return RegisterModelResponse(name=name, version=version, sha256=sha)

@app.post("/infer/{model_name}/{model_version}", response_model=InferenceResponse, dependencies=[Depends(require_api_key)])
def api_infer(model_name: str, model_version: str, req: InferenceRequest, db: Session = Depends(get_db)):
    """
    RUNS AN INFERENCE (PREDICTION) AND AUDITS IT.

    This is the core "Runtime" logic.
    1.  **Load**: Fetches the specific model version from the DB.
    2.  **Run**: Executes the model on the input data.
    3.  **Explain**: Generates a human-understandable explanation (why did it say yes/no?).
    4.  **Audit**: Writes a tamper-evident record to the ledger.

    Returns:
        - The prediction output.
        - The explanation.
        - The cryptographic hash verification of this event.
    """
    try:
        ma = load_latest_model(db, model_name, model_version)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    t0 = time.perf_counter()
    try:
        output, _, feature_names, x = run_inference(db, ma, req.input)
        # ---------------------------------------------------------
        # EXPLAINABILITY STEP
        # We deserialize the model again (or keep it in memory) to inspect its
        # internal weights/coefficients for the explanation.
        # ---------------------------------------------------------
        import joblib, io
        model = joblib.load(io.BytesIO(ma.artifact_bytes))
        explanation = explain(model, feature_names, x)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    latency_ms = (time.perf_counter() - t0) * 1000.0

    # ---------------------------------------------------------
    # AUDIT LEDGER STEP
    # We record everything: Who (model), What (input/output), Why (explanation), When (timestamp).
    # This call calculates the cryptographic hash linking to the previous event.
    # ---------------------------------------------------------
    event_hash = write_audit_event(
        db=db,
        model_name=model_name,
        model_version=model_version,
        model_sha256=ma.artifact_sha256,
        input_obj=req.input,
        output_obj=output,
        explanation_obj=explanation,
        latency_ms=latency_ms,
    )

    return InferenceResponse(
        model={"name": model_name, "version": model_version, "sha256": ma.artifact_sha256},
        output=output,
        explanation=explanation,
        audit_event_hash=event_hash,
    )

@app.get("/audits", response_model=AuditListResponse, dependencies=[Depends(require_api_key)])
def api_list_audits(db: Session = Depends(get_db), limit: int = 25, cursor: int | None = None):
    """
    RETRIEVES THE AUDIT LOG.

    Allows compliance officers or auditors to inspect the history of decisions.
    Supports pagination via `cursor` (ID based) for efficiency.
    """
    q = db.query(AuditEvent).order_by(AuditEvent.id.desc())
    if cursor is not None:
        q = q.filter(AuditEvent.id < cursor)

    rows = q.limit(min(max(limit, 1), 100)).all()
    items = [
        AuditItem(
            id=r.id,
            created_at=r.created_at.isoformat(),
            model_name=r.model_name,
            model_version=r.model_version,
            model_sha256=r.model_sha256,
            event_hash=r.event_hash,
            prev_hash=r.prev_hash,
            latency_ms=r.latency_ms,
        )
        for r in rows
    ]
    next_cursor = items[-1].id if items else None
    return AuditListResponse(items=items, next_cursor=next_cursor)
