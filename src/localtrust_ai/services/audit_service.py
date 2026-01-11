"""
AUDIT SERVICE - THE "BLACK BOX" RECORDER
This service handles writing events to the append-only ledger.

Core Logic:
1.  Read the hash of the VERY LAST event in the database (`prev_hash`).
2.  Combine it with the new event data.
3.  Calculate the new `event_hash`.
4.  Write the new record.

This creates a linked list of hashes (Hash Chain).
Event N cannot be modified without invalidating the hashes of Event N+1, N+2, etc.
"""
import json
import time
from typing import Any, Dict, Tuple
from sqlalchemy.orm import Session
from ..models import AuditEvent
from ..utils_hash import canonical_json, ledger_hash

def get_last_event_hash(db: Session) -> str:
    """Fetches the hash of the most recent audit entry (genesis is empty string)."""
    last = db.query(AuditEvent).order_by(AuditEvent.id.desc()).first()
    return last.event_hash if last else ""

def write_audit_event(
    db: Session,
    model_name: str,
    model_version: str,
    model_sha256: str,
    input_obj: Dict[str, Any],
    output_obj: Any,
    explanation_obj: Dict[str, Any],
    latency_ms: float,
) -> str:
    """
    Commits a traceable inference event to the database.
    Returns the computed cryptographic hash of this event.
    """
    # 1. Get the link to the past
    prev = get_last_event_hash(db)

    # 2. Prepare the payload (what we want to secure)
    payload = {
        "model_name": model_name,
        "model_version": model_version,
        "model_sha256": model_sha256,
        "input": input_obj,
        "output": output_obj,
        "explanation": explanation_obj,
        "latency_ms": latency_ms,
    }
    
    # 3. Cryptographic binding: This event is now inseparable from the history.
    event_hash = ledger_hash(prev, payload)

    # 4. Save to DB
    ev = AuditEvent(
        model_name=model_name,
        model_version=model_version,
        model_sha256=model_sha256,
        input_json=canonical_json(input_obj),
        output_json=canonical_json(output_obj),
        explanation_json=canonical_json(explanation_obj),
        prev_hash=prev,
        event_hash=event_hash,
        latency_ms=float(latency_ms),
    )
    db.add(ev)
    db.commit()
    return event_hash
