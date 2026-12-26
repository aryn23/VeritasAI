# VeritasAI — AI-Powered Misinformation Detection & Claim Verification System

VeritasAI is a full-stack, evidence-grounded claim verification platform built with **FastAPI**, **PostgreSQL + SQLAlchemy**, **Scikit-learn / XGBoost**, **Sentence Transformers**, **ChromaDB**, **DeBERTa NLI**, **Groq (pluggable LLM provider interface)**, and **React + Vite + Tailwind CSS**.

The system **never** labels claims true or false based solely on an LLM response — verdicts come strictly from retrieved evidence evaluated by a Natural Language Inference (NLI) model, paired with a classical ML baseline signal and citation-grounded explanations.

---

## Architecture

```text
React + Tailwind Frontend (Vite)
        |
        v
FastAPI Backend (/api/v1)  <--->  PostgreSQL (SQLAlchemy)
        |
        +---> Branch 1: ML Baseline (LIAR TF-IDF Logistic Regression)
        +---> Branch 2: Sentence Transformers (all-MiniLM-L6-v2)
                            |
                            v
                        ChromaDB (veritas_evidence: 5,183 SciFact abstracts)
                            |
                            v
              NLI Cross-Encoder (DeBERTa-v3-base-mnli-fever-anli)
                            |
                            v
          Verification Engine (conflict + low-evidence handling)
                            |
                            v
        Grounded Explainer (Groq API + safe deterministic fallback)
```

---

## Quick Start (Local Development)

### 1. Environment Configuration
```bash
cd /Volumes/D/Projects/VeritasAI
cp .env.example .env
# Optional (Phase 7): add your GROQ_API_KEY in .env to enable live Groq explanations.
# Without a key, VeritasAI cleanly uses its deterministic citation-grounded fallback.
```

### 2. Start PostgreSQL via Docker
```bash
docker compose up -d postgres
```

### 3. Run the FastAPI Backend
```bash
source .venv/bin/activate
cd backend
uvicorn app.main:app --reload
```
- API Docs (Swagger UI): http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/api/v1/health

### 4. Run the React + Tailwind Frontend
```bash
cd /Volumes/D/Projects/VeritasAI/frontend
npm install
npm run dev
```
- Dashboard: http://localhost:5173

---

## Full-Stack Docker Deployment

```bash
cd /Volumes/D/Projects/VeritasAI
docker compose up --build
```
- Frontend: http://localhost:3000
- Backend: http://localhost:8000/docs

---

## Reproducing Data, Models, Vector DB & Ablation

```bash
cd /Volumes/D/Projects/VeritasAI
source .venv/bin/activate

python -m ml.src.download_datasets   # Download LIAR, SciFact, FEVER claims
python -m ml.src.audit_datasets      # Schema, license & leakage audit
python -m ml.src.train_classifiers   # Train LogReg / RF / XGBoost & save best
python -m ml.src.ingest_evidence     # Embed 5,183 SciFact abstracts into ChromaDB
python -m ml.src.evaluate_pipeline   # Run 4-system ablation on SciFact dev (300 claims)
```

---

## Running Tests & Frontend Build

```bash
# Backend unit & API tests
cd /Volumes/D/Projects/VeritasAI/backend && ../.venv/bin/pytest -v

# ML label mapping & leakage tests
cd /Volumes/D/Projects/VeritasAI && .venv/bin/pytest -v ml/tests

# Frontend production build
npm --prefix /Volumes/D/Projects/VeritasAI/frontend run build
```

---

## Real Benchmark Summary

- **Phase 3 (LIAR test, leak-free):** Logistic Regression **60.95%** acc / **59.08%** macro-F1 *(selected on valid macro-F1: 62.88%)* | Random Forest **63.99%** acc / **61.86%** macro-F1 | XGBoost **59.94%** acc / **58.12%** macro-F1.
- **Phase 9 (SciFact `dev`, n=300):** ML-Only **22.50%** F1 → ML+Retrieval **30.25%** F1 (**75.67%** Recall@5) → ML+Retrieval+NLI **54.65%** F1 (**55.67%** acc) → Full Hybrid **54.65%** F1 (100% citation grounding).

See [docs/datasets.md](docs/datasets.md) and [docs/experiments.md](docs/experiments.md) for full details, licenses, and limitations.
