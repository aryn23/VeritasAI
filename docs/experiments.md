# VeritasAI Experiments & Ablation Study

All results below were produced by running the actual scripts in this repository — no values are estimated or fabricated.

---

## 1. Phase 3 — Classical ML Comparison (LIAR Binary, Leak-Free)

- **Script:** `ml/src/train_classifiers.py`
- **Raw data cleanup:** `10,269 -> 10,249` (20 duplicates removed) `-> 10,238` (11 train↔val/test overlaps removed)
- **Validation / Test sizes:** `1,284` / `1,283` (untouched official splits)
- **Features:** Text-only `TfidfVectorizer(ngram_range=(1, 2), max_features=15000, min_df=2, sublinear_tf=True)` fitted strictly inside each `Pipeline`. Speaker history count columns were excluded to avoid inference-time leakage.
- **Model selection criterion:** `validation.f1_macro`

| Model | Valid Acc | Valid Macro-F1 | Test Acc | Test Macro-F1 | Train Time |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Logistic Regression** *(selected)* | **65.81%** | **62.88%** | 60.95% | 59.08% | 0.17 s |
| Random Forest | 64.49% | 61.27% | 63.99% | 61.86% | 0.33 s |
| XGBoost | 63.94% | 61.13% | 59.94% | 58.12% | 1.87 s |

**Key takeaway:** Wording patterns alone cap around ~60–64% accuracy on political statements, confirming that misinformation detection requires **evidence retrieval + NLI**, not text classification alone.

---

## 2. Phase 9 — 4-System Ablation Study (SciFact Held-Out `dev`)

- **Script:** `ml/src/evaluate_pipeline.py`
- **Artifact:** `ml/artifacts/ablation_results.json`
- **Claims evaluated:** **300** held-out SciFact `dev` claims
- **Evidence store:** Persistent ChromaDB (`veritas_evidence`, **5,183** real SciFact abstracts embedded with `all-MiniLM-L6-v2`)
- **NLI model:** `MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli` (`{0: SUPPORTS, 1: NOT_ENOUGH_INFO, 2: REFUTES}` loaded dynamically from `model.config.id2label`)
- **Device:** Apple Silicon `mps`

| System | Accuracy | Macro P | Macro R | Macro F1 | Recall@5 | Avg Latency |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. ML-Only (LIAR TF-IDF)** | 27.33% | 20.24% | 32.63% | 22.50% | — | 0.22 ms |
| **2. ML + ChromaDB Retrieval** | 47.00% | 41.52% | 38.51% | 30.25% | 75.67% | 9.49 ms |
| **3. ML + Retrieval + NLI** | **55.67%** | **55.29%** | **54.29%** | **54.65%** | **75.67%** | 379.22 ms |
| **4. Full Hybrid (+ Explainer)** | **55.67%** | **55.29%** | **54.29%** | **54.65%** | **75.67%** | 369.60 ms |

### Observations & Honest Limitations
1. **Domain shift kills ML-only:** A political text classifier achieves just 22.5% Macro-F1 on scientific claims and cannot output `NOT_ENOUGH_INFO`.
2. **Semantic similarity ≠ factual support:** ChromaDB retrieves a relevant gold document in the top 5 for **75.67%** of claims, yet a naive similarity threshold only reaches **30.25% Macro-F1** because contradictory papers are still topically similar!
3. **NLI delivers the biggest jump (+24.4% Macro-F1):** Adding `DeBERTa-v3-base-mnli-fever-anli` lifts Macro-F1 from **30.25% → 54.65%**, flags conflicting evidence on **7.0%** of claims, and abstains (`low_evidence`) on **28.67%**.
4. **Explainer preserves verdict integrity:** The explanation layer (20-claim slice) achieved **100% citation grounding** without changing a single NLI verdict. *Note:* `GROQ_API_KEY` was not configured during this run, so `deterministic_fallback` was used; once a Groq key is added to `.env`, re-running `python -m ml.src.evaluate_pipeline` will measure Groq latency & citation grounding directly.
5. **Metric caveat:** In SciFact `claims_dev.jsonl`, all 300 claims (including `NOT_ENOUGH_INFO`) include `cited_doc_ids`, so `Recall@5` measures whether any cited abstract was retrieved among the top 5 passages.
6. **Future improvement:** Chunking abstracts to individual **sentences** (instead of whole abstracts) and adding a cross-encoder reranker would likely push both `Recall@5` and NLI `F1` significantly higher.
