# Ethiopian Medical Telegram Data Warehouse & Analytics Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![dbt](https://img.shields.io/badge/dbt-DuckDB-orange.svg)](https://getdbt.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-green.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An end-to-end data engineering pipeline and analytical warehouse for collecting, processing, transforming, and serving Ethiopian Telegram channel data across medical, pharmaceutical, and cosmetic sectors.

---

## 🏛️ System Architecture

```
+--------------------------+     +--------------------------+     +--------------------------+
|  Telegram Channels       |     |  Data Lake Ingestion     |     |  DuckDB Raw Storage      |
|  - CheMed12              | --> |  - src/scraper.py        | --> |  - raw.telegram_messages |
|  - LobeliaCosmetics      |     |  - JSON & JPG artifacts  |     |  - src/load_to_duckdb.py |
|  - tikvahpharma          |     +--------------------------+     +--------------------------+
|  - et_medicine           |                                                   |
+--------------------------+                                                   v
                                                                  +--------------------------+
+--------------------------+     +--------------------------+     |  dbt Transformation Layer|
|  FastAPI Analytical API  | <---|  Analytical Marts        | <---|  - stg_messages (view)   |
|  - /api/channel-         |     |  - dim_channels (table)  |     |  - profiles.yml          |
|    performance           |     |  - fact_post_performance |     |  - dbt_project.yml       |
+--------------------------+     +--------------------------+     +--------------------------+
```

---

## 🚀 Quick Start Guide

### 1. Installation & Environment Setup
```bash
git clone https://github.com/yordanos64/medical-telegram-warehouse.git
cd medical-telegram-warehouse

# Install dependencies
pip install -r requirements.txt
```

### 2. Ingest Data Lake & Load to DuckDB
```bash
# Scraping / raw data lake population
python3 src/scraper.py

# Ingest JSON files into DuckDB raw storage
python3 src/load_to_duckdb.py
```

### 3. Run dbt Transformations
```bash
cd medical_warehouse
dbt run --profiles-dir ..
```

### 4. Launch FastAPI Analytical Gateway
```bash
uvicorn api.main:app --reload --port 8000
```
Access endpoint: `http://localhost:8000/api/channel-performance`

---

## 🧪 Automated Testing

Execute unit and integration tests across data lake generation and DuckDB transformations:
```bash
PYTHONPATH=. pytest -v
```

---

## 📄 Technical Report

For detailed architecture diagrams, mathematical engagement formulas, schema configurations, and verification logs, read the full technical report in [REPORT.md](file:///home/yordanos/Documents/medical%20telegram%20warehouse/REPORT.md).
