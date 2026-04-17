# FinPilot AI — Complete Interview Guide

This guide explains every architectural decision, design pattern, and technology choice in the project. Use it to prepare for technical interviews at AI/ML engineering, backend engineering, and GenAI product roles.

---

## Table of Contents

1. [Elevator Pitch](#1-elevator-pitch)
2. [System Architecture Deep Dive](#2-system-architecture-deep-dive)
3. [LLM Integration — Ollama & Structured Outputs](#3-llm-integration--ollama--structured-outputs)
4. [Why the LLM Is NOT the Source of Truth](#4-why-the-llm-is-not-the-source-of-truth)
5. [Pydantic & Schema Design](#5-pydantic--schema-design)
6. [Database Design (SQLAlchemy + SQLite)](#6-database-design-sqlalchemy--sqlite)
7. [Service-Oriented Architecture](#7-service-oriented-architecture)
8. [Anomaly Detection](#8-anomaly-detection)
9. [Forecasting Module](#9-forecasting-module)
10. [RAG Pipeline](#10-rag-pipeline)
11. [OCR Module](#11-ocr-module)
12. [API Design (FastAPI)](#12-api-design-fastapi)
13. [Testing Strategy](#13-testing-strategy)
14. [Production Readiness](#14-production-readiness)
15. [What I Would Do Differently / Extend](#15-what-i-would-do-differently--extend)
16. [Common Interview Questions & Model Answers](#16-common-interview-questions--model-answers)

---

## 1. Elevator Pitch

> "FinPilot AI is a local-first AI finance copilot. It combines a FastAPI backend with Ollama-powered natural language understanding, deterministic SQL-based analytics, scikit-learn anomaly detection, XGBoost forecasting, and optional RAG over uploaded financial documents. Everything runs on your machine — no external APIs, no data leaving your device. The key design principle is that the LLM handles language; the database handles numbers."

**Why this project stands out:**
- Demonstrates real LLM orchestration, not just chatbot wrapping
- Shows separation of concerns between AI and deterministic systems
- Includes classical ML (anomaly detection + forecasting) alongside generative AI
- Production patterns: async SQLAlchemy, structured outputs, retry logic, service layers
- Local deployment shows privacy-conscious engineering

---

## 2. System Architecture Deep Dive

### Layered Architecture

```
Request → FastAPI Router → Service Layer → Repository → SQLite
                              │
                              ├── Ollama Client (LLM)
                              ├── ML Modules (sklearn, xgboost)
                              └── RAG Pipeline (chromadb, sentence-transformers)
```

### Why Each Layer Exists

**Routers** (`app/api/routes/`):
- Thin — only HTTP concerns (request parsing, status codes, error responses)
- No business logic; delegates immediately to services
- This makes routes independently testable and swappable

**Services** (`app/services/`):
- Orchestrate the business workflow
- Decide which tools to call (LLM, DB, ML)
- Example: `parse_and_create_transaction` calls Ollama, normalizes the output, then writes to DB

**Repositories** (`app/repositories/`):
- Single place for all SQL queries
- Services never write raw SQL — they call repository methods
- Easy to swap SQLite for PostgreSQL — only repos change

**Clients** (`app/clients/`):
- `OllamaClient` is the only place that makes HTTP calls to Ollama
- Isolating external calls means mocking for tests is trivial
- Retry logic and JSON extraction are in one place

**ML** (`app/ml/`):
- Completely separate from the LLM
- Uses classical algorithms that give deterministic, reproducible results
- The LLM can optionally *explain* anomalies in NL, but it doesn't detect them

---

## 3. LLM Integration — Ollama & Structured Outputs

### How Ollama Works

Ollama exposes a local HTTP server at `localhost:11434`. We call `/api/generate` with a prompt and get back a response. This is equivalent to calling the OpenAI API but fully local.

```python
POST /api/generate
{
  "model": "llama3.2:latest",
  "prompt": "...",
  "stream": false
}
```

### Structured Output Strategy

The challenge with LLMs: they output free-form text, but we need typed Python objects.

**Our approach (JSON schema prompting):**
1. Convert the Pydantic model to JSON Schema using `model.model_json_schema()`
2. Append the schema to the prompt: "Respond with ONLY valid JSON matching this schema"
3. Parse the response with `model.model_validate_json(raw_text)`
4. If parsing fails → retry with a stricter prompt (up to `OLLAMA_MAX_RETRIES` times)

```python
async def generate_structured(self, prompt, schema_class, retries=3):
    schema = schema_class.model_json_schema()
    for attempt in range(retries):
        raw = await self.generate(strict_json_prompt)
        try:
            return schema_class.model_validate_json(self._extract_json(raw))
        except ValidationError:
            # retry with stricter instructions
            pass
    raise OllamaError("Failed after retries")
```

**Why not use Ollama's native structured output feature?**
- `llama3.2` supports it via the `format` parameter, but support varies by model version
- Our approach works with any Ollama-compatible model, making it more portable
- We get explicit control over retry/fallback behavior

**JSON extraction trick:**
```python
def _extract_json(self, text: str) -> str:
    # Strip markdown code fences if the model included them
    # Find first { or [ to handle leading prose
```
Models sometimes wrap JSON in markdown backticks or write an explanation before the JSON. We handle both cases.

### Confidence Scores

Every `ExtractedTransaction` includes a `confidence: float` field. If confidence < 0.7, we set `needs_clarification=True` and store the reason. This allows the frontend to prompt users for confirmation rather than silently inserting bad data.

---

## 4. Why the LLM Is NOT the Source of Truth

This is the most important architectural principle in the project and a frequent interview question.

### The Problem with LLM-as-Calculator

If you ask an LLM "how much did I spend on food in March?", it will confidently hallucinate a number. LLMs are trained to produce plausible-sounding text, not to query databases.

### Our Solution

| Task | Who handles it | Why |
|------|---------------|-----|
| "I spent $45 at Walmart" → extract fields | LLM | Natural language understanding |
| Total spend in March | SQL `SUM()` query | Deterministic, accurate |
| Budget remaining | Python arithmetic | No hallucination risk |
| Is this transaction unusual? | Isolation Forest | Reproducible, explainable |
| Next month's predicted spend | XGBoost on historical data | Quantifiable uncertainty |
| "What does my lease say about..." | RAG (retrieve → LLM) | Grounded in source text |

### Data Flow for "Add a transaction from chat"

```
1. User: "I paid $34.50 at Starbucks this morning on my credit card"
2. → OllamaClient.generate_structured() → ExtractedTransaction {
       type: "expense", amount: 34.50, merchant: "Starbucks",
       category: null, transaction_date: "today", payment_method: "credit card"
   }
3. → date_parser.parse_date("today") → 2025-04-17
4. → normalizer.normalize_category(null) → null (will prompt for clarification)
5. → TransactionCreate validated by Pydantic (amount > 0, date valid, etc.)
6. → TransactionRepository.create() → DB write
7. → Return TransactionRead with id, confidence, needs_clarification
```

The LLM contributed step 2. Everything else is deterministic Python/SQL.

---

## 5. Pydantic & Schema Design

### Two Schema Families

**`schemas/transaction.py`** — HTTP boundary schemas:
- `TransactionCreate`: input validation when creating via API
- `TransactionRead`: serialized response (includes DB fields like `id`, `created_at`)
- `TransactionUpdate`: partial updates (all fields optional)

**`schemas/llm.py`** — LLM structured output contracts:
- `ExtractedTransaction`: what the LLM must return when parsing NL input
- `IntentClassification`: route user intent to the correct service
- `AnomalyResult`, `ForecastResult`, `RAGAnswer`: typed responses from ML/RAG modules

### Why Separate These?

The LLM's `ExtractedTransaction` has looser constraints than `TransactionCreate`:
- `transaction_date` is `Optional[str]` in LLM schema (LLM might say "yesterday")
- `transaction_date` is `date` in `TransactionCreate` (resolved absolute date)

This prevents LLM output from bypassing validation. The normalization step acts as a contract translator.

### Pydantic v2 Patterns Used

```python
@field_validator("currency")
@classmethod
def uppercase_currency(cls, v: str) -> str:
    return v.upper()

model_config = {"from_attributes": True}  # ORM mode for SQLAlchemy objects
```

`from_attributes=True` means we can do `TransactionRead.model_validate(orm_object)` — Pydantic reads from ORM attributes rather than dict keys.

---

## 6. Database Design (SQLAlchemy + SQLite)

### Why Async SQLAlchemy

FastAPI is async-first. Synchronous DB calls block the event loop. We use:
- `aiosqlite` driver for SQLite async support
- `AsyncSession` for all queries
- `async_sessionmaker` for session factory

```python
engine = create_async_engine("sqlite+aiosqlite:///./data/finpilot.db")
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession)
```

### Why SQLite for MVP

- Zero configuration — no database server to spin up
- Perfect for local portfolio demos
- Schema is identical to PostgreSQL (just change the connection URL)
- SQLAlchemy's ORM abstracts the dialect differences

**To switch to PostgreSQL:**
```python
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/finpilot
```
That's the only change needed — no service or repository code changes.

### ORM Design Decisions

```python
class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(SAEnum(TransactionType))
    # ...
```

- `Mapped[T]` typing (SQLAlchemy 2.0 style) gives IDE type inference
- `SAEnum` enforces the `expense|income|transfer` constraint at DB level
- `confidence` and `needs_clarification` stored in DB so they can be queried/filtered later

### Repository Pattern

Each repository class owns all SQL for its domain:

```python
class TransactionRepository:
    async def category_breakdown(self, month, year) -> list[dict]:
        # complex aggregation query here, not in the service
```

This means services stay simple and don't contain SQL strings.

---

## 7. Service-Oriented Architecture

### The Transaction Parsing Pipeline

```python
async def parse_and_create_transaction(text: str, db: AsyncSession) -> TransactionRead:
    # 1. LLM extraction
    extracted = await client.generate_structured(prompt, ExtractedTransaction)
    # 2. Date resolution
    resolved_date = parse_date(extracted.transaction_date)
    # 3. Normalization
    create_data = TransactionCreate(
        category=normalize_category(extracted.category),
        merchant=normalize_merchant(extracted.merchant),
        ...
    )
    # 4. DB write via repository
    tx = await repo.create(create_data, confidence=extracted.confidence)
    # 5. Return typed response
    return TransactionRead.model_validate(tx)
```

Each step is independently testable. The LLM step can be mocked in tests.

### Analytics Service — Fully Deterministic

```python
async def get_monthly_summary(month, year, db) -> MonthlySummary:
    totals = await repo.monthly_totals_by_type(month, year)  # SQL GROUP BY
    top_cats = await repo.category_breakdown(month, year)    # SQL GROUP BY
    return MonthlySummary(
        total_income=totals.get("income", 0.0),
        total_expenses=totals.get("expense", 0.0),
        net=income - expenses,  # Python arithmetic, not LLM
    )
```

No LLM involved. The numbers come from SQL. This is where you'd catch the interviewer's eye — you understand the reliability boundary.

---

## 8. Anomaly Detection

### Algorithm Choice: Isolation Forest

**Why Isolation Forest?**
- Unsupervised — no need for labeled "anomaly" training data (we don't have any)
- Works well on tabular financial data
- O(n log n) training, fast inference
- Produces a continuous anomaly score (not just binary)
- scikit-learn implementation is battle-tested

**Feature Engineering:**
```python
amounts = [tx.amount for tx in transactions]
day_of_week = [tx.transaction_date.weekday() for tx in transactions]
cat_encoded = LabelEncoder().fit_transform(categories)
X = np.column_stack([amounts, day_of_week, cat_encoded])
```

We encode three features:
1. **Amount** — the most important signal (unusually high/low spend)
2. **Day of week** — weekend spending patterns differ from weekdays
3. **Category** — a $500 spend in Electronics is less anomalous than $500 in Coffee

**Contamination parameter:**
`contamination=0.05` means we expect ~5% of transactions to be anomalous. This is tunable.

**Statistical fallback explanation:**
```python
z_score = (amount - mean) / std
if z_score > 2:
    reason = f"Amount is {z_score:.1f}σ above mean"
```
We compute z-scores to provide human-readable explanations alongside the ML score.

### Evaluation Approach

For a production system, you'd evaluate with:
- **Precision**: Of flagged anomalies, what % are truly anomalous?
- **Recall**: Of true anomalies, what % did we catch?
- Ground truth: user feedback ("this was indeed unusual" vs. "this was expected")

With seed data, the $890 Apple Store charge and the $5000 test transaction should reliably be flagged.

---

## 9. Forecasting Module

### Dual-Mode Design

```python
if len(totals) >= MIN_MONTHS_FOR_ML:
    predictions, method = _xgboost_forecast(totals, horizon)
else:
    predictions, method = _wma_forecast(totals, horizon)
```

**Baseline (WMA — Weighted Moving Average):**
- Recent months weighted more heavily
- Works with as little as 2 months of data
- Predictable, interpretable
- `method="weighted_moving_average"` in the response so consumers know what they're getting

**Advanced (XGBoost with lag features):**
- Features: last 3 months of spend → predict next month
- Auto-regressive: predictions feed back as inputs for multi-step forecasting
- Requires ≥ 4 months of history

```python
for i in range(lags, len(totals)):
    X.append(totals[i-3:i])  # lag-1, lag-2, lag-3
    y.append(totals[i])       # target: current month
```

**Why not Prophet?**
- Prophet requires ~1 year of data and has complex seasonality configuration
- For MVP with limited data, XGBoost with lag features is more appropriate
- Prophet would be the next step once sufficient history exists (noted in roadmap)

**Confidence communication:**
```python
confidence_note = f"XGBoost model trained on {n_months} months. Moderate confidence."
```
We always tell the consumer which method was used and how much data backed it. This is a production-quality transparency principle.

---

## 10. RAG Pipeline

### Architecture

```
PDF/TXT Upload
      │
      ▼
Text Extraction (pypdf for PDFs)
      │
      ▼
Chunking (512 chars, 64-char overlap)
      │
      ▼
Embedding (sentence-transformers: all-MiniLM-L6-v2)
      │
      ▼
ChromaDB (local persistent vector store)
      │
      ▼
Query: embed question → cosine similarity search → top-5 chunks
      │
      ▼
Ollama: "Answer this question using only the context below..."
      │
      ▼
RAGAnswer { answer, sources, grounded }
```

### Why sentence-transformers?

- Runs fully locally — no OpenAI embeddings API
- `all-MiniLM-L6-v2` is fast (80ms/batch on CPU) and good quality
- 384-dimensional embeddings, suitable for ChromaDB's HNSW index

### Why ChromaDB?

- Local persistent storage (no server process required)
- Cosine similarity search built in
- Python-native API
- Easy to replace with FAISS or Weaviate if scale requires

### Groundedness Check

```python
grounded = any(
    word.lower() in answer.lower()
    for r in retrieved
    for word in r["text"].split()[:10]
)
```
A heuristic: if key words from retrieved chunks appear in the answer, it's likely grounded. Production would use NLI-based faithfulness scoring (e.g., with `cross-encoder/nli-deberta-v3-base`).

### Chunking Strategy

Fixed-size chunks (512 chars) with overlap (64 chars) ensure:
- No sentence is cut off at a chunk boundary and lost
- Embeddings are small enough for meaningful similarity search
- Large documents don't produce single unwieldy embeddings

---

## 11. OCR Module

### Pipeline

```
Receipt Image (JPEG/PNG)
      │
      ▼
EasyOCR (runs locally, no API)
      │
      ▼
Raw text: "WHOLE FOODS MARKET\n$47.32\n01/15/2025\nVISA"
      │
      ▼
Ollama: "Parse this receipt OCR text into a transaction"
      │
      ▼
ExtractedTransaction → normalize → save to DB (source="ocr")
```

### Why EasyOCR over Tesseract?

- EasyOCR has better accuracy on receipts with varying fonts
- Python-native API (no system binary dependency)
- Supports 80+ languages with the same API
- GPU acceleration available when a GPU is present

### Source Tracking

Every transaction has a `source` field: `chat | manual | ocr | import`. This allows:
- Auditing where data came from
- Filtering to review OCR-sourced transactions (may need human verification)
- Analytics on data quality by source

---

## 12. API Design (FastAPI)

### Why FastAPI?

- Native async support matches our async SQLAlchemy and httpx usage
- Automatic OpenAPI docs at `/docs`
- Pydantic integration — request validation is automatic
- High performance (on par with Go/Node for I/O-bound workloads)
- Type hints everywhere = excellent IDE support

### Dependency Injection

```python
@router.get("/transactions/")
async def list_transactions(db: AsyncSession = Depends(get_db)):
    ...
```

`get_db` is a generator that yields a session and closes it after the request. In tests, we override it to inject a test database. This is the FastAPI DI pattern — not a framework-specific ORM session hack.

### HTTP Status Codes

| Scenario | Status |
|----------|--------|
| Created resource | 201 |
| Successful query | 200 |
| Not found | 404 |
| Invalid input | 422 (automatic from Pydantic) |
| Server error | 500 (global handler) |
| Delete success | 204 (no body) |

### Error Handling

```python
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error("unhandled_exception", ...)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
```

We catch unhandled exceptions globally and log them with structlog. In production, this would also send to Sentry/Datadog.

---

## 13. Testing Strategy

### Test Pyramid

```
            ┌──────────────┐
            │  E2E / Manual│  (curl demos)
           ┌┴──────────────┴┐
           │  Integration   │  (tests/test_*.py with real SQLite)
          ┌┴────────────────┴┐
          │   Unit Tests     │  (tests/test_utils.py)
         └──────────────────┘
```

### Integration Tests (No Mocks for DB)

We use a real in-memory SQLite instance for integration tests, not mocks. This ensures:
- Queries actually execute
- Constraints are enforced
- Aggregations return real numbers

```python
@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///./data/test_finpilot.db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield session
    # teardown: drop all tables
```

### Mocking the LLM

For tests that don't need real LLM calls (e.g., testing that routes return 201), we test the manual transaction endpoint instead. For tests that need to verify LLM parsing, we'd use `unittest.mock.AsyncMock` to patch `generate_structured`.

### What We Test

- CRUD correctness for transactions
- Monthly summary arithmetic
- Category breakdown percentages
- Budget threshold logic (ok/warning/exceeded)
- Anomaly detection flags an outlier
- Date parser handles all relative expressions
- Normalizer maps aliases correctly

---

## 14. Production Readiness

### What's Already Production-Ready

1. **Async all the way** — non-blocking from HTTP handler to DB
2. **Structured logging** — structlog with JSON output in production mode
3. **Configuration management** — Pydantic settings, .env file, no hardcoded values
4. **Input validation** — Pydantic validates all inputs at API boundary
5. **Retry logic** — LLM calls retry up to 3 times with progressive prompt hardening
6. **Source tracking** — every transaction knows how it was created
7. **Confidence scores** — LLM uncertainty is surfaced, not hidden
8. **Global error handler** — unhandled exceptions don't leak stack traces

### What Would Be Added Before Real Production

1. **Authentication** — JWT or API key middleware
2. **Rate limiting** — per-user limits on LLM endpoints (they're expensive)
3. **Alembic migrations** — schema changes tracked in version control
4. **Connection pooling** — for PostgreSQL (not needed for SQLite)
5. **Caching** — Redis for monthly summaries (they're expensive SQL aggregations)
6. **Monitoring** — Prometheus metrics, Grafana dashboards
7. **CI/CD** — GitHub Actions with `pytest` and `ruff` checks

---

## 15. What I Would Do Differently / Extend

### Short Term
- Add **Prophet** forecasting for seasonal patterns (needs ~12 months of data)
- Add **LangGraph** agent loop for multi-turn financial conversations
- Add **evaluation harness**: precision/recall on anomaly detection, RMSE on forecasts, faithfulness score for RAG

### Medium Term
- Add **CSV/OFX import** to ingest bank statement exports
- Add **recurring expense detection** as a first-class feature with alerts
- Add **goal tracking** — savings goals with projected completion dates

### Architecture Evolution
- Switch to **PostgreSQL** with connection pooling for multi-user support
- Add a **message queue** (Redis Streams) for async LLM processing
- **Stream** LLM responses back to the client via Server-Sent Events

---

## 16. Common Interview Questions & Model Answers

---

**Q: Why didn't you just use LangChain?**

A: LangChain adds abstraction over things I wanted to understand and control: the LLM HTTP call, the retry logic, the JSON extraction. For a portfolio project, showing that I understand what's happening at each layer is more valuable than using a framework that hides it. In production, a team would evaluate whether LangChain/LlamaIndex's abstractions save enough development time to justify the dependency. For this scope, direct Ollama API calls with custom structured output handling demonstrates deeper understanding.

---

**Q: How do you handle LLM hallucinations in financial data?**

A: Three layers of protection:
1. **Schema enforcement** — LLM must return JSON matching a Pydantic schema. If it doesn't, we retry. If it keeps failing, we raise an error rather than accepting bad data.
2. **Validation before DB write** — `TransactionCreate` validates amounts (must be > 0), dates (must be parseable), and currencies (normalized to uppercase).
3. **Confidence flagging** — If the LLM's own confidence score is < 0.7, we set `needs_clarification=True` and don't auto-confirm the transaction.

The LLM never computes balances or totals — those come from SQL.

---

**Q: What's the difference between RAG and fine-tuning for this use case?**

A: Fine-tuning would bake financial document knowledge into the model weights, making it static and requiring retraining as documents change. RAG is retrieval-based: documents are indexed in a vector store, and the most relevant chunks are fetched at query time. For FinPilot, users upload their own bank statements, lease agreements, and receipts that are unique to them — fine-tuning on these would require per-user models, which is infeasible. RAG is the right architecture because it handles dynamic, user-specific documents without any model retraining.

---

**Q: Why Isolation Forest for anomaly detection? Why not a rule-based approach?**

A: Rule-based detection (e.g., "flag if amount > $X") requires manual threshold calibration per user and category. A $500 grocery bill is normal for one user and extreme for another. Isolation Forest is unsupervised and learns the normal distribution from each user's actual transaction history. It handles multi-dimensional patterns — a transaction can be anomalous because of its amount, its day-of-week, or its category combination, not just one dimension alone. Rule-based would miss correlated anomalies. The tradeoff is interpretability: Isolation Forest gives a score but not a plain-English reason, which is why we supplement it with z-score calculation for the human-readable explanation.

---

**Q: How would you scale this to 10,000 users?**

A: Several changes:
1. **Database**: Switch to PostgreSQL with connection pooling (asyncpg + pgBouncer)
2. **LLM calls**: Queue them in Redis Streams — LLM inference is slow (1-5s), so requests should be processed asynchronously
3. **Vector store**: Separate ChromaDB instance per user or use a namespace per user in a shared instance
4. **Anomaly detection**: Pre-compute scores nightly in a background job (Celery/APScheduler) rather than on-demand
5. **Caching**: Cache monthly summaries in Redis with a 1-hour TTL
6. **OCR**: Run in a worker process (not the web process) since EasyOCR is CPU-heavy
7. **Auth**: Add JWT middleware with user context threading through all services

---

**Q: The LLM sometimes returns wrong categories. How do you handle that?**

A: Three mechanisms:
1. **Normalizer** (`utils/normalizer.py`): maps common LLM outputs ("food", "dining", "restaurant") to canonical categories ("Food & Dining"). This handles synonyms.
2. **Confidence + clarification flag**: If the LLM isn't confident about a category, it sets `needs_clarification=True` and `clarification_reason`. The frontend can prompt the user to confirm.
3. **Manual correction via PATCH**: Any transaction can be corrected via `PATCH /transactions/{id}`. Over time, corrected data could be used for few-shot examples in future prompts (retrieval-augmented prompting).

---

**Q: How do you evaluate your RAG pipeline?**

A: Currently with a heuristic groundedness check (does the answer contain words from the retrieved chunks?). For production, I'd add:
- **Faithfulness**: NLI model checking if the answer is entailed by the context (e.g., `cross-encoder/nli-deberta-v3-base`)
- **Answer relevance**: Embed the question and answer, check cosine similarity
- **Context precision**: Are the retrieved chunks actually relevant to the question? (scored by relevance)
- **RAGAS framework**: standardized RAG evaluation metrics

---

**Q: What's the hardest part of building this locally vs. using cloud APIs?**

A: Three things:
1. **Model quality**: `llama3.2:latest` is good but not GPT-4 level. Structured output compliance requires more careful prompting and more retries.
2. **Latency**: Local inference is slower (2-8s per request on CPU). This is fine for a copilot but would be problematic for synchronous user-facing requests at scale. Solution: async processing, streaming responses.
3. **Embedding model quality**: `all-MiniLM-L6-v2` is fast but not state-of-the-art. `nomic-embed-text` (also local via Ollama) gives better RAG retrieval quality.

The upside: complete privacy, no per-token costs, no rate limits, and no vendor lock-in.

---

*This guide covers the architectural thinking behind every major component. The goal is to be able to explain any file in the project from first principles.*
