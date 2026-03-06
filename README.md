# LocalTrust AI (MVP)
**Transparent, auditable inference for ML models — self-hosted, open, verifiable.**

LocalTrust AI is a minimal backend that:
- registers a model artifact (e.g., scikit-learn)
- runs inference via API
- generates a simple explanation (linear contribution / tree importances / fallback)
- writes every decision into an **append-only audit ledger** (hash-chained)

> Goal: turn “AI black boxes” into systems you can *explain, verify and audit*.

---

## Why this exists 
AI is everywhere, but organizations struggle with:
- “Why did the model decide this?”
- “Which version made this decision?”
- “Can we prove integrity for compliance / disputes?”

LocalTrust AI answers with: **trace + explain + hash-chain**.

---

## Quickstart

### 1) Install
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -e .
```

### 2) Run
```bash
uvicorn localtrust_ai.main:app --reload
```

### 3) Register a model

Use the provided example:

```bash
pip install requests
python examples/train_and_register_model.py
```

### 4) Inference
```bash
curl -s -X POST "http://127.0.0.1:8000/infer/credit-mini/v1" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-localtrust-key" \
  -d '{"input":{"age":33,"income":2100,"is_student":1}}' | jq
```

### 5) List audits
```bash
curl -s "http://127.0.0.1:8000/audits?limit=25" \
  -H "X-API-Key: dev-localtrust-key" | jq
```

## API Summary

- `POST /models/register` (multipart form)
- `POST /infer/{model_name}/{model_version}` (json)
- `GET /audits` (pagination via cursor)

## Security Notes (MVP)

- API key via `X-API-Key` in config.
- Store models in DB (SQLite) as bytes; in production move to object storage + checks.

## License

MIT

---
