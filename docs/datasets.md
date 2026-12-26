# VeritasAI Dataset Audit & Label Design

All figures below were generated directly from the downloaded raw datasets via `ml/src/audit_datasets.py` (`data/processed/audit_summary.json`).

---

## 1. Sources & Licenses

| Dataset | Official Source | License | Role in VeritasAI |
| :--- | :--- | :--- | :--- |
| **LIAR** | https://huggingface.co/datasets/ucsbnlp/liar (raw TSV archive: `sites.cs.ucsb.edu/~william/data/liar_dataset.zip`) | **Unspecified / Unknown** (no explicit standard open-source license in original release; PolitiFact-derived; used here strictly for academic/educational study) | **Text-only ML classification** benchmark (Phase 3). *No evidence corpus included.* |
| **SciFact** | https://scifact.apps.allenai.org/ (raw tarball: `scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz`) | **CC BY-NC 2.0** (non-commercial; S2ORC abstracts under **ODC-By**) | **Primary end-to-end evidence retrieval + NLI + verification** benchmark (Phases 5–9). Ships with 5,183 real scientific abstracts (`corpus.jsonl`). |
| **FEVER** | https://fever.ai/ (`train.jsonl`, `shared_task_dev.jsonl`) | **CC BY-SA 3.0** (Wikipedia Copyright Policy; baseline code is Apache 2.0) | **Large-scale 3-way claim verification** benchmark & future Wikipedia evidence expansion. Full `wiki-pages.zip` (~1.5 GB) is deferred until needed. |

---

## 2. Schemas & Audited Counts

### 2.1 LIAR (TSV, no header row — parsed with `quoting=3`)
- **Columns (14):** `id`, `label`, `statement`, `subject`, `speaker`, `speaker_job`, `state_info`, `party_affiliation`, `barely_true_counts`, `false_counts`, `half_true_counts`, `mostly_true_counts`, `pants_on_fire_counts`, `context`
- **Important:** Speaker history count columns (`*_counts`) must **not** be used in our claim-text classifier because new user claims submitted to VeritasAI will not carry PolitiFact speaker histories.

| Split | Rows | Missing Values (train/val/test) | Within-Split Duplicates |
| :--- | ---: | :--- | ---: |
| `train` | 10,269 | `speaker_job` (2,902), `state_info` (2,211), `context` (100) | 20 |
| `valid` | 1,284 | `speaker_job` (345), `state_info` (279), `context` (12) | 1 |
| `test` | 1,283 | `speaker_job` (329), `state_info` (264), `context` (17) | 0 |

**6-class counts (`train`):** `half-true` 2,123 | `false` 1,998 | `mostly-true` 1,966 | `true` 1,683 | `barely-true` 1,657 | `pants-fire` 842

**Binary mapping (`ml/src/label_mapping.py`):**
- `0` (*unreliable*): `pants-fire`, `false`, `barely-true`, `half-true` → **6,620** train / **864** valid / **823** test
- `1` (*reliable*): `mostly-true`, `true` → **3,649** train / **420** valid / **460** test
- *Class imbalance note:* ~64.5% vs 35.5%. Always evaluate **Precision, Recall, and F1** alongside Accuracy.

**Cross-split leakage detected:** `train_vs_valid`: **6**, `train_vs_test`: **5**, `valid_vs_test`: **0**. These overlaps will be removed from `train` during Phase 3 preparation so evaluation stays leak-free.

---

### 2.2 SciFact (JSONL + Scientific Abstract Corpus)
- **Corpus (`corpus.jsonl`):** **5,183** abstracts; keys: `["abstract", "doc_id", "structured", "title"]`. `doc_id` values originate from **S2ORC** (do **not** assume they are PubMed IDs when constructing URLs).
- **Claim keys (`train`/`dev`):** `["cited_doc_ids", "claim", "evidence", "id"]`
- **Claim keys (`test`):** `["claim", "id"]` — official **unlabeled** leaderboard test split.

| Split | Rows | `SUPPORTS` | `REFUTES` | `NOT_ENOUGH_INFO` | Conflicting Multi-Doc | Within-Split Dupes |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `train` | 809 | 332 | 173 | 304 | 0 | 2 |
| `dev` | 300 | 124 | 64 | 112 | 0 | 0 |
| `test` | 300 | *(unlabeled)* | *(unlabeled)* | *(unlabeled)* | 0 | 3 |

**Cross-split leakage detected:** `train_vs_dev`: **2**, `train_vs_test`: **1**, `dev_vs_test`: **0**.

---

### 2.3 FEVER (JSONL Claims)
- **Claim keys:** `["claim", "evidence", "id", "label", "verifiable"]`
- **Canonical label mapping:** `SUPPORTS` → `SUPPORTS`, `REFUTES` → `REFUTES`, `NOT ENOUGH INFO` → `NOT_ENOUGH_INFO`.

| Split | Rows | `SUPPORTS` | `REFUTES` | `NOT_ENOUGH_INFO` | Within-Split Dupes |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `train` | 145,449 | 80,035 (55.0%) | 29,775 (20.5%) | 35,639 (24.5%) | 9,984 |
| `dev` (`shared_task_dev`) | 19,998 | 6,666 (33.3%) | 6,666 (33.3%) | 6,666 (33.3%) | 405 |

**Cross-split leakage detected:** `train_vs_dev`: **3**.

---

## 3. Critical Design Decisions (Why We Keep Datasets Separate)

1. **No blind label merging:** LIAR measures truthfulness *without evidence*; FEVER and SciFact measure *evidence-based stance* (`SUPPORTS`, `REFUTES`, `NOT_ENOUGH_INFO`). Merging them creates contradictory supervision.
2. **Track A (Text-only ML Baseline — Phase 3):** Uses **LIAR** (binary and optional 6-class benchmark) with `train`/`valid`/`test` strictly separated and duplicates/overlaps dropped from `train`.
3. **Track B (Evidence Retrieval + NLI + RAG — Phases 5–9):** Uses **SciFact** (`corpus.jsonl` + `claims_train.jsonl` + held-out `claims_dev.jsonl`) as our real, verifiable, laptop-friendly evidence base, with optional FEVER expansion later.
4. **No fabricated URLs or evidence:** Every ChromaDB document will retain its real `dataset`, `doc_id`, and `title` metadata from the source corpus.
