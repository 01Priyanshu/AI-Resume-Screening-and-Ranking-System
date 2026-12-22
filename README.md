@'
# TalentLens V2

### Evidence-Based Retrieval & Analytics Platform

Developed by Priyanshu Patra

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-yellow)
![React](https://img.shields.io/badge/React-Frontend-blue)
![Docker](https://img.shields.io/badge/Docker-Containerized-blue)
![Tests](https://img.shields.io/badge/Tests-95%20Passed-green)
![Version](https://img.shields.io/badge/Version-2.0.0-purple)

[![TalentLens CI](https://github.com/01Priyanshu/AI-Resume-Screening-and-Ranking-System/actions/workflows/talentlens-ci.yml/badge.svg)](https://github.com/01Priyanshu/AI-Resume-Screening-and-Ranking-System/actions/workflows/talentlens-ci.yml)

TalentLens is an experimental NLP, information retrieval and analytical platform addressing keyword-based retrieval errors, contextual evidence extraction, retrieval scalability and system reliability.

V2 represents an independent engineering extension of the original internship project.

[Original Project Documentation](README.legacy.md)

> Research demonstration using synthetic profiles exclusively. Not intended for real hiring or automated employment decisions.

## Executive Dashboard

![Executive Dashboard](docs/talentlens/dashboard.png)

## Engineering Highlights

| Metric | Measured Result |
|---|---:|
| Synthetic profiles | 100,000 |
| Technical job families | 8 |
| Canonical technical skills | 40 |
| Extracted skill annotations | 564,721 |
| Dataset generation throughput | 34,551 profiles/sec |
| Skill extraction throughput | 2,654 profiles/sec |
| DuckDB ingestion throughput | 78,310 profiles/sec |
| Hybrid NDCG@10 improvement over BM25 | 49.59% |
| Optimized NDCG@10 | 0.9727 |
| Two-stage retrieval acceleration | 6.85x |
| Optimized median retrieval latency | 4.34 ms |
| Peak API throughput | 183.56 requests/sec |
| Successful API requests | 3,040/3,040 |
| Automated tests | 95 |

All measurements originate from controlled synthetic benchmarks and local development environments.

## Business and Engineering Challenges

Traditional keyword-based retrieval may incorrectly interpret learning objectives, unsupported skill mentions and aspirational statements as demonstrated technical evidence.

TalentLens investigates these problems through:

- Contextual technical skill extraction
- Comparative information retrieval evaluation
- Two-stage retrieval optimization
- Analytical data warehousing
- Robustness and identity invariance testing
- API resource management
- Interactive business intelligence dashboards

## 1. Data Engineering and NLP

- Reproducible generation of 100,000 synthetic profiles
- Eight technical job families and 40 canonical skills
- PDF, DOCX and TXT document processing
- Evidence-aware skill extraction
- Structured Parquet feature storage
- DuckDB analytical warehouse

### Extraction Benchmark

| Metric | Keyword Baseline | Evidence-Aware |
|---|---:|---:|
| Precision | 72.85% | 100% |
| Recall | 100% | 100% |
| F1 | 84.29% | 100% |
| False positives | 210,446 | 0 |

The perfect extraction results apply only to the controlled template-generated dataset.

A separate 16-case contextual challenge suite produced:

| Metric | Keyword Baseline | Evidence-Aware |
|---|---:|---:|
| F1 | 68.57% | 83.33% |
| False positives | 11 | 2 |

The evidence-aware approach achieved a 21.53% relative F1 improvement on the challenge suite.

## 2. Information Retrieval

Six retrieval algorithms were evaluated across 24 reference queries and 100,000 synthetic profiles.

![Retrieval Benchmarks](docs/talentlens/retrieval.png)

| Method | NDCG@10 | Precision@10 | Median Latency |
|---|---:|---:|---:|
| Keyword | 0.5290 | 0.6042 | 3.74 ms |
| TF-IDF | 0.2892 | 0.3333 | 28.46 ms |
| BM25 | 0.6391 | 0.7083 | 259.23 ms |
| LSA | 0.2784 | 0.3542 | 11.02 ms |
| Evidence-aware | 0.9537 | 1.0000 | 3.76 ms |
| Hybrid | 0.9561 | 1.0000 | 29.83 ms |

The hybrid retrieval method improved NDCG@10 by 49.59% relative to BM25.

Precision@10 represents synthetic document relevance, not real-world applicant suitability.

## 3. Retrieval Optimization

| Configuration | NDCG@10 | Median Latency |
|---|---:|---:|
| Full hybrid | 0.9561 | 29.68 ms |
| Two-stage, pool 100 | 0.9727 | 4.34 ms |
| Two-stage, pool 500 | 0.9673 | 4.81 ms |
| Two-stage, pool 1000 | 0.9650 | 4.95 ms |
| Two-stage, pool 2000 | 0.9686 | 5.11 ms |

The 100-document retrieval pool achieved a 6.85x acceleration while improving measured NDCG@10.

The optimized method changes retrieval ordering and does not guarantee identical results to the full hybrid method.

These measurements describe in-process retrieval latency rather than end-to-end HTTP response latency.

## 4. Analytical Warehouse

| Warehouse Metric | Result |
|---|---:|
| Source profiles | 100,000 |
| Warehouse profiles | 100,000 |
| Skill annotations | 564,721 |
| Ingestion time | 1.277 seconds |
| Ingestion throughput | 78,310 profiles/sec |
| Warehouse size | 18.76 MiB |
| Identifier reconciliation | Successful |

DuckDB supports SQL-based profile exploration, evidence search, technical skill aggregation and corpus analytics.

The hybrid information retrieval engine is evaluated separately from the warehouse API.

## 5. Responsible AI Evaluation

![Responsible AI](docs/talentlens/responsible-ai.png)

- 16 authored contextual extraction challenge cases
- 12 exact challenge-case matches
- 83.33% challenge-set F1
- 200 paired fictional identity perturbation experiments
- Evidence-aware and hybrid scoring invariance under the tested perturbations

These controlled evaluations do not establish demographic fairness, legal compliance or real-world hiring suitability.

## 6. API Load Testing

| Workers | Requests | Success Rate | Requests/sec | P95 Latency |
|---:|---:|---:|---:|---:|
| 5 | 40 | 100% | 102.29 | 162.06 ms |
| 25 | 200 | 100% | 183.56 | 284.82 ms |
| 50 | 400 | 100% | 179.18 | 655.90 ms |
| 100 | 800 | 100% | 178.31 | 1356.06 ms |
| 200 | 1600 | 100% | 157.71 | 3362.00 ms |

All 3,040 requests across eight analytical API workloads completed successfully.

Throughput saturation and increased tail latency at higher concurrency remain opportunities for further optimization.

## System Architecture

```mermaid
flowchart TD
    A[Synthetic Corpus] --> B[Document Processing]
    B --> C[Evidence Extraction]
    C --> D[Parquet Features]
    D --> E[DuckDB Warehouse]
    D --> F[Retrieval Evaluation]
    F --> G[Two-Stage Optimization]
    G --> H[Benchmark Reports]
    I[Responsible AI Evaluation] --> H
    E --> J[FastAPI]
    H --> J
    J --> K[API Resource Controls]
    K --> L[React Dashboard]
    L --> M[Docker Deployment]
    N[Automated Tests] --> O[GitHub Actions]
    M --> O
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Languages | Python, JavaScript, SQL |
| NLP and retrieval | TF-IDF, BM25, LSA, scikit-learn |
| Data engineering | Pandas, NumPy, PyArrow, Parquet |
| Analytics | DuckDB |
| Document processing | pypdf, python-docx |
| Backend | FastAPI, Uvicorn |
| Frontend | React, Vite, Recharts |
| Testing | pytest, HTTPX, Ruff |
| Deployment | Docker, Docker Compose |
| CI | GitHub Actions |

## Getting Started

```bash
git clone https://github.com/01Priyanshu/AI-Resume-Screening-and-Ranking-System.git
cd AI-Resume-Screening-and-Ranking-System
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS and Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements-v2.txt
```

## Reproduce the Benchmarks

Execute from a fresh checkout:

```bash
python -m talent_v2.synthetic_data --rows 100000 --output data/talent_v2/profiles.jsonl
python -m talent_v2.extraction_benchmark
python -m talent_v2.ranking_benchmark --repeats 3
python -m talent_v2.optimization_benchmark --repeats 5
python -m talent_v2.responsible_ai
python -m talent_v2.warehouse
```

The warehouse creation step requires a fresh warehouse file. Benchmark timings may vary with hardware and dependency versions.

Generated datasets and local reports are excluded from version control.

## Docker Deployment

After generating the dataset and reports:

```bash
docker compose -f compose.talentlens.yaml up --build -d
```

- Dashboard: http://127.0.0.1:8766/dashboard
- API documentation: http://127.0.0.1:8766/docs
- Health check: http://127.0.0.1:8766/api/health

The container uses non-root execution, a read-only root filesystem and read-only data volumes.

## API Endpoints

| Method | Endpoint |
|---|---|
| GET | /api/health |
| GET | /api/overview |
| GET | /api/roles |
| GET | /api/scenarios |
| GET | /api/skills |
| GET | /api/job-families |
| GET | /api/profiles |
| GET | /api/profiles/{id} |
| GET | /api/reports/{name} |
| POST | /api/search |

## Quality Assurance

```bash
ruff check talent_v2/ tests_v2/
python -m pytest tests_v2/ -q
python -m pip check
```

Verified results:

- 95 automated tests passed
- Python linting and dependency validation passed
- Docker production image built successfully
- Non-root runtime validation passed
- GitHub Actions Linux and Docker validation passed

## Reproducible Evidence

Original benchmark reports:

[Benchmark Reports](docs/talentlens/benchmarks)

Reference Linux container dependencies:

[Environment Snapshot](docs/talentlens/environment-linux.txt)

## Limitations

- The corpus is synthetic and template-generated.
- Relevance annotations are predefined research labels.
- Results do not establish real-world hiring effectiveness.
- Contextual skill extraction retains linguistic limitations.
- Identity perturbation tests are limited in scope.
- Retrieval optimization may change document ordering.
- API tail latency increases at higher concurrency.
- The application is a local research demonstration, not a production recruitment service.

## Author

**Priyanshu Patra**

MS Data Science, Analytics and Engineering  
Arizona State University

- GitHub: https://github.com/01Priyanshu
- LinkedIn: https://www.linkedin.com/in/priyanshu-patra-01gg/
- Portfolio: https://01priyanshu.github.io/Priyanshu-Patra/

Independent V2 engineering extension focused on NLP, information retrieval, scalable analytics, data engineering and responsible AI.

'@ | Set-Content -Path README.md -Encoding utf8