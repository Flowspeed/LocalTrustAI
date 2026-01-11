import json
import joblib
import requests
import numpy as np
from sklearn.linear_model import LogisticRegression

API = "http://127.0.0.1:8000"
API_KEY = "dev-localtrust-key"

def main():
    # dataset finto: 3 feature numeriche
    X = np.array([
        [20, 1200, 1],
        [45, 3000, 0],
        [33, 2200, 1],
        [50, 5000, 0],
        [29, 1800, 1],
    ], dtype=float)
    y = np.array([1, 0, 1, 0, 1], dtype=int)

    model = LogisticRegression()
    model.fit(X, y)

    # salva artifact bytes in memoria
    import io
    buf = io.BytesIO()
    joblib.dump(model, buf)
    buf.seek(0)

    schema = {
        "features": {
            "age": "float",
            "income": "float",
            "is_student": "int"
        }
    }

    files = {"artifact": ("model.joblib", buf.read(), "application/octet-stream")}
    data = {
        "name": "credit-mini",
        "version": "v1",
        "task": "predict_proba",
        "framework": "sklearn",
        "feature_schema_json": json.dumps(schema)
    }

    r = requests.post(
        f"{API}/models/register",
        headers={"X-API-Key": API_KEY},
        data=data,
        files=files,
        timeout=30,
    )
    print(r.status_code, r.text)

if __name__ == "__main__":
    main()
