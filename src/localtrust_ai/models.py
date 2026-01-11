from sqlalchemy import String, Integer, DateTime, LargeBinary, Text, Float
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from .db import Base

class ModelArtifact(Base):
    __tablename__ = "model_artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    version: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    framework: Mapped[str] = mapped_column(String(32), default="sklearn")
    task: Mapped[str] = mapped_column(String(32), default="predict")  # predict | predict_proba
    feature_schema_json: Mapped[str] = mapped_column(Text)  # json string (pydantic-friendly)
    artifact_bytes: Mapped[bytes] = mapped_column(LargeBinary)
    artifact_sha256: Mapped[str] = mapped_column(String(64), index=True)

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    model_name: Mapped[str] = mapped_column(String(120), index=True)
    model_version: Mapped[str] = mapped_column(String(64), index=True)
    model_sha256: Mapped[str] = mapped_column(String(64), index=True)

    input_json: Mapped[str] = mapped_column(Text)
    output_json: Mapped[str] = mapped_column(Text)
    explanation_json: Mapped[str] = mapped_column(Text)

    # ledger-style integrity
    prev_hash: Mapped[str] = mapped_column(String(64), default="")
    event_hash: Mapped[str] = mapped_column(String(64), index=True)

    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
