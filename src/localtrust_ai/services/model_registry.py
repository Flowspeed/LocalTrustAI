"""
MODEL REGISTRY SERVICE
This service handles the lifecycle of machine learning models within the system.

Responsibilities:
1.  **Registration**: Accepting raw bytes (pickle) and metadata, and storing them safely.
2.  **Schema Validation**: Ensuring that when we run the model, the input data matches what the model expects.
    We convert the incoming JSON dictionary into a numpy array (vector) that Scikit-learn understands.
3.  **Loading**: Retrieving the correct version from the database.
4.  **Inference execution**: Actually calling `.predict()` or `.predict_proba()`.
"""

from typing import Dict, Any, Tuple, List
import joblib
import io
import json
import numpy as np
from sqlalchemy.orm import Session
from ..models import ModelArtifact
from ..utils_hash import sha256_bytes

def _validate_schema_and_build_vector(feature_schema_json: str, payload: Dict[str, Any]) -> Tuple[List[str], np.ndarray]:
    """
    Validates input data against the model's schema and converts it to a Feature Vector.
    
    Example Schema: {"age": "float", "income": "float"}
    Example Payload: {"age": 25, "income": 50000}
    Result: [25.0, 50000.0] (as numpy array)
    
    This prevents running the model with missing or wrong data, which would cause confusing crashes.
    """
    schema = json.loads(feature_schema_json)
    features: Dict[str, str] = schema["features"]
    names = list(features.keys())

    vec = []
    for name in names:
        t = features[name]
        v = payload.get(name, None)
        if v is None:
            raise ValueError(f"Missing feature '{name}'")

        if t in ("float", "number"):
            vec.append(float(v))
        elif t in ("int", "integer", "bool"):
            vec.append(int(v))
        else:
            # per MVP: solo numeriche
            raise ValueError(f"Unsupported feature type '{t}' for '{name}' (MVP supports numeric only)")
    x = np.array([vec], dtype=float)
    return names, x

def register_model(
    db: Session,
    name: str,
    version: str,
    task: str,
    framework: str,
    feature_schema_json: str,
    artifact_bytes: bytes
) -> str:
    """
    Saves the model to the DB.
    Calculates SHA256 first so we can verify integrity later.
    """
    digest = sha256_bytes(artifact_bytes)
    obj = ModelArtifact(
        name=name,
        version=version,
        task=task,
        framework=framework,
        feature_schema_json=feature_schema_json,
        artifact_bytes=artifact_bytes,
        artifact_sha256=digest,
    )
    db.add(obj)
    db.commit()
    return digest

def load_latest_model(db: Session, name: str, version: str) -> ModelArtifact:
    """Finds the most recently registered model with this name/version pair."""
    obj = (
        db.query(ModelArtifact)
        .filter(ModelArtifact.name == name, ModelArtifact.version == version)
        .order_by(ModelArtifact.id.desc())
        .first()
    )
    if not obj:
        raise ValueError("Model not found")
    return obj

def run_inference(db: Session, model_artifact: ModelArtifact, payload: Dict[str, Any]) -> Tuple[Any, Dict[str, Any], List[str], np.ndarray]:
    """
    Core Logic:
    1. Deserializes the model from bytes (joblib.load).
    2. Builds the input vector.
    3. Runs prediction.
    """
    model = joblib.load(io.BytesIO(model_artifact.artifact_bytes))
    feature_names, x = _validate_schema_and_build_vector(model_artifact.feature_schema_json, payload)

    if model_artifact.task == "predict_proba" and hasattr(model, "predict_proba"):
        out = model.predict_proba(x).tolist()
    else:
        out = model.predict(x).tolist()

    return out, {}, feature_names, x
