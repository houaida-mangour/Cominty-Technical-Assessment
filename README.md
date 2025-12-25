# Cominty Indicator Matching API

 **Goal:** Automatically align external indicator reports (e.g., from auditors or partners) 
with a canonical reference catalog  despite paraphrasing, unit mismatches, or granularity differences using semantic embeddings + rule-based validation.

---

## Quick Start (Docker)

```bash
# 1. Clone the project
git clone https://github.com/houaida-mangour/Cominty-Technical-Assessment.git  
cd Cominty-Technical-Assessment

# 2. Configure credentials
create .env
# → Edit .env with Supabase & Gemini API keys:
      #SUPABASE_URL=...
      #SUPABASE_KEY=...
      #GEMINI_API_KEY=...


# 3. Launch
docker-compose up --build

# API ready at: http://localhost:8000/docs
# Batch report processing:

docker exec -it cominty-indicator-matcher python process_external_report.py
```
# Architecture & Design Overview

## 1️⃣ System Architecture

This project implements a FastAPI-based microservice for aligning external business indicators (ESG, HR, finance) with a canonical reference catalog.

**Workflow:**

  1. Load external indicators from CSV.

  2. Generate embeddings for external and reference indicators using Google Gemini (gemini-embedding-001).

  3. Store reference embeddings in Supabase + pgvector for fast vector search.

  4. Match external indicators to reference indicators via a multi-signal similarity pipeline.

  5. Produce structured JSON output (external_report_matching_results.json) with match confidence and reasoning.

**Key Features:**

  Async I/O: All database queries, embedding calls, and vector searches are asynchronous.

  Deterministic behavior: Tie-breaking rules for duplicate scores.

  Scalable: Supabase vector storage can handle millions of embeddings efficiently.

## 2️⃣ Tool Choices & Rationale
| Component        | Choice                                   | Reason                                                                                                          |
| ---------------- | ---------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| API Framework    | **FastAPI**                              | High-performance async framework, automatic Swagger/OpenAPI docs, easy to deploy                                |
| Embeddings       | **Google Gemini `gemini-embedding-001`** | 1536-dimensional embeddings, excellent semantic understanding, optimized for short text similarity              |
| Vector Database  | **Supabase + pgvector (HNSW index)**     | Managed PostgreSQL with native vector search, fast approximate nearest neighbors, scalable and production-ready |
| Data Validation  | **Pydantic**                             | Automatic request and response validation via FastAPI models |
| Containerization | **Docker**                               | Ensures reproducibility and easy deployment across environments                                                 |
| Package Manager  | **uv**                                   | Fast Python package installer and virtual environment manager                                                   |

**Why these choices:** 
  Gemini embeddings capture semantic meaning beyond exact words.
  Supabase + pgvector enables fast similarity search and future scaling.



## 3️⃣ Similarity Logic & Threshold
The matching algorithm combines multiple signals:

1. ***Type Filtering (Hard Constraint):***
  Only indicators of the same type (integer, decimal, percentage, text, yes_no) are considered.

2. ***Semantic Similarity (Soft Constraint):***
  * Embeddings for {label} + {definition} are generated.
  * Cosine similarity measures conceptual alignment between external and reference indicators.

3. ***Re-ranking with Multiple Signals:***

Final Score = 0.80 × Semantic Similarity + 0.15 × Lexical Similarity + 0.05 × Unit Boost
* Semantic (80%): Robust to paraphrases and synonym usage.
* Lexical (15%): Fuzzy string match for similar wording.
* Unit Compatibility (5%): Small boost if units align.

4. **Deduplication Rule:**

If multiple candidates have similar scores (within 0.02), the lowest reference_id is selected.

5. **Threshold Selection:**
* Similarity Threshold: 0.75
* Reasoning: Balances precision and recall. Above 0.75 → likely same concept; below → create new indicator.
* Empirically validated with ESG/HR datasets to reduce false positives while allowing creation of new indicators when necessary.

**Outcome:**
* Deterministic, explainable matching decisions.
* Confidence scores and reasoning provided for every external indicator.
* Supports batch processing of CSVs with structured JSON results.

## 4️⃣ Data Management & Supabase Integration

The reference indicator catalog is stored in Supabase using PostgreSQL with the pgvector extension.

At application startup, reference indicators are loaded from a CSV file, enriched with a combined textual representation (label + definition), embedded using the Gemini embedding model, and persisted in the database.

Each indicator is stored with its metadata (type, unit, definition) and a 1536-dimensional vector embedding. A HNSW index is created on the embedding column to enable fast approximate nearest neighbor search using cosine similarity.

Semantic search is performed via a PostgreSQL RPC function that computes vector similarity directly in the database. This allows efficient filtering and ranking of candidate indicators before applying final decision logic in the application layer.

When no sufficiently similar indicator is found, a new reference indicator is created, embedded, and persisted in Supabase, allowing the system to improve over time.

## 5️⃣ Batch Processing & JSON Reporting
The system includes an asynchronous batch processor for external CSV reports:
* Loads external indicators.
* Computes embeddings and queries the reference vector store.
* Applies multi-signal matching and deduplication.
* Generates a structured JSON report  (extexternal_report_matching_results.json) including:
  * Metadata (timestamp, source files, embedding model, similarity threshold)
  * Statistics (total processed, matched, new created, confidence levels)
  * Detailed results for each external indicator (match status, reference id, confidence, reasoning)


## 📁 Project Structure

```bash
.
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application & API endpoints
│   ├── models.py                  # Pydantic data models (request/response schemas)
│   ├── data_loader.py             # CSV loading & preprocessing logic
│   ├── vector_store.py            # Supabase integration & vector similarity search
│   └── matcher.py                 # Multi-stage matching logic & decision engine
│
├── supabase/
│   └── migrations/
│       └── 001_create_indicators_table.sql
│
├── synthetic_reference_indicators.csv
├── synthetic_external_report.csv
│
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
