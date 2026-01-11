from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

class FeatureSchema(BaseModel):
    # definizione semplice: nome -> tipo
    # es: {"age":"float", "income":"float", "is_student":"int"}
    features: Dict[str, str]

class RegisterModelResponse(BaseModel):
    name: str
    version: str
    sha256: str

class InferenceRequest(BaseModel):
    # singolo record: {"age": 42, "income": 25000, ...}
    input: Dict[str, Any]

class InferenceResponse(BaseModel):
    model: Dict[str, str]
    output: Any
    explanation: Dict[str, Any]
    audit_event_hash: str

class AuditItem(BaseModel):
    id: int
    created_at: str
    model_name: str
    model_version: str
    model_sha256: str
    event_hash: str
    prev_hash: str
    latency_ms: float

class AuditListResponse(BaseModel):
    items: List[AuditItem]
    next_cursor: Optional[int] = Field(default=None, description="Use as ?cursor=<id> for pagination")
