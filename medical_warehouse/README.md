cat << 'EOF' > README.md
# Medical Telegram Data Warehouse Platform

An end-to-end serverless data engineering platform designed to process, model, and analyze metrics from public Ethiopian pharmaceutical and cosmetic Telegram feeds.

## 🏗️ Architecture Blueprint
- **Data Lake Zone:** Structured, partitioned flat file store using local raw directory JSON structures.
- **Warehouse DB:** Lightweight, serverless storage structures utilizing embedded analytical DuckDB engines.
- **Transformation Tooling:** Full modern modular star-schema lifecycle management using dbt Core.
- **Exposing API Layer:** Production-ready metadata extraction queries handled entirely via FastAPI.

## 🚀 Getting Started

### 1. Ingestion Pipeline
```bash
python src/scraper.py
python scripts/load_to_duckdb.py
```

### 2. Transformation Models Compile
```bash
cd medical_warehouse
dbt run
cd ..
```

### 3. Launch Web Server Dashboard Analytics Gateway
```bash
PYTHONPATH=. python -m uvicorn api.main:app --reload
```
EOF
