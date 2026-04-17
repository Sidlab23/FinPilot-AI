# FinPilot AI

A **production-style, local-first AI finance copilot** powered by Ollama (`llama3.2:latest`). Runs entirely on your machine — no external APIs, no data leaving your device.

---

## Architecture Overview

```
User Request
     │
     ▼
FastAPI Router
     │
     ├─► Transaction Service ──► Ollama Client (NL → JSON extraction)
     │         │                        │
     │         └─────────────► Repository (SQLAlchemy + SQLite)
     │
     ├─► Analytics Service ──► Repository (deterministic SQL aggregation)
     │
     ├─► Budget Service ──────► Repository
     │
     ├─► Anomaly Detector ───► IsolationForest (scikit-learn)
     │
     ├─► Forecaster ─────────► XGBoost / WMA (classical ML)
     │
     ├─► RAG Service ────────► sentence-transformers → ChromaDB → Ollama
     │
     └─► OCR Service ────────► EasyOCR → Ollama extraction
```

**Design principle: The LLM is NOT the source of truth for numbers.**
All financial calculations use SQL and Python. The LLM is used only for:
- Natural language → structured JSON extraction
- Conversational response generation
- Retrieval-grounded document Q&A

---

## Project Structure

```
finpilot-ai/
├── app/
│   ├── main.py                  # FastAPI app, lifespan, middleware
│   ├── core/
│   │   ├── config.py            # Pydantic settings
│   │   └── logging.py           # structlog configuration
│   ├── api/
│   │   └── routes/
│   │       ├── health.py
│   │       ├── transactions.py
│   │       ├── reports.py
│   │       ├── budgets.py
│   │       ├── anomalies.py
│   │       ├── forecast.py
│   │       └── documents.py
│   ├── schemas/
│   │   ├── transaction.py       # TransactionCreate/Read/Update
│   │   └── llm.py               # All LLM structured output schemas
│   ├── models/
│   │   ├── transaction.py       # SQLAlchemy ORM
│   │   ├── budget.py
│   │   └── document.py
│   ├── repositories/
│   │   ├── transaction_repo.py
│   │   └── budget_repo.py
│   ├── services/
│   │   ├── transaction_service.py
│   │   ├── analytics_service.py
│   │   └── budget_service.py
│   ├── clients/
│   │   └── ollama_client.py     # Async Ollama HTTP wrapper
│   ├── utils/
│   │   ├── date_parser.py       # Relative date resolution
│   │   └── normalizer.py        # Category/merchant normalization
│   ├── ml/
│   │   ├── anomaly_detector.py  # Isolation Forest
│   │   └── forecaster.py        # XGBoost / WMA
│   ├── rag/
│   │   ├── embedder.py          # sentence-transformers
│   │   ├── chunker.py
│   │   ├── vector_store.py      # ChromaDB
│   │   └── rag_service.py       # Ingest + query pipeline
│   ├── ocr/
│   │   └── ocr_service.py       # EasyOCR + LLM extraction
│   └── db/
│       └── base.py              # Async SQLAlchemy engine/session
├── tests/
│   ├── conftest.py
│   ├── test_transactions.py
│   ├── test_reports.py
│   ├── test_budgets.py
│   ├── test_anomaly.py
│   └── test_utils.py
├── scripts/
│   └── seed_data.py
├── data/                        # SQLite DB + ChromaDB (gitignored)
├── requirements.txt
├── .env.example
├── pytest.ini
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.ai) installed and running
- `llama3.2:latest` pulled: `ollama pull llama3.2:latest`

### 1. Create and activate virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note**: `easyocr` requires PyTorch. If you don't need OCR, comment it out in `requirements.txt`.

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work out of the box)
```

### 4. Create data directory

```bash
mkdir -p data
```

### 5. Seed sample data

```bash
python scripts/seed_data.py
```

### 6. Start the server

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

---

## API Reference

### Health
```bash
curl http://localhost:8000/health
```

### Parse Natural Language Transaction
```bash
curl -X POST http://localhost:8000/transactions/parse \
  -H "Content-Type: application/json" \
  -d '{"text": "spent $45 at Whole Foods yesterday on groceries"}'
```

### Create Manual Transaction
```bash
curl -X POST http://localhost:8000/transactions/ \
  -H "Content-Type: application/json" \
  -d '{
    "type": "expense",
    "amount": 45.50,
    "merchant": "Whole Foods",
    "category": "Food & Dining",
    "transaction_date": "2025-03-15",
    "payment_method": "Credit Card"
  }'
```

### List Transactions
```bash
curl "http://localhost:8000/transactions/?limit=20&category=Food+%26+Dining"
```

### Monthly Summary
```bash
curl "http://localhost:8000/reports/monthly-summary?month=3&year=2025"
```

### Category Breakdown
```bash
curl "http://localhost:8000/reports/category-breakdown?month=3&year=2025"
```

### Create Budget
```bash
curl -X POST http://localhost:8000/budgets/ \
  -H "Content-Type: application/json" \
  -d '{
    "category": "Food & Dining",
    "monthly_limit": 400.0,
    "month": 3,
    "year": 2025
  }'
```

### Check Budget Status
```bash
curl "http://localhost:8000/budgets/check?month=3&year=2025"
```

### Run Anomaly Detection
```bash
curl http://localhost:8000/anomalies/run
```

### Forecast Monthly Spend
```bash
curl http://localhost:8000/forecast/monthly
```

### Upload Document for RAG
```bash
curl -X POST http://localhost:8000/documents/upload \
  -F "file=@/path/to/statement.pdf"
```

### Query Documents
```bash
curl -X POST http://localhost:8000/documents/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What are my recurring charges?"}'
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI + Uvicorn |
| LLM | Ollama (`llama3.2:latest`) |
| Structured Outputs | Pydantic v2 + JSON schema prompting |
| Database | SQLite (async via aiosqlite) |
| ORM | SQLAlchemy 2.0 async |
| Anomaly Detection | scikit-learn IsolationForest |
| Forecasting | XGBoost with lag features / WMA baseline |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector Store | ChromaDB (local persistent) |
| OCR | EasyOCR |
| Logging | structlog |

---

## Roadmap

- [ ] Alembic migrations for schema evolution
- [ ] Prophet-based seasonal forecasting
- [ ] LangGraph agent loop for multi-step queries
- [ ] CSV/OFX/QIF import
- [ ] Frontend dashboard (React/Streamlit)
- [ ] Evaluation harness with precision/recall metrics
