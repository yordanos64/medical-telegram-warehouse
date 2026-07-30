# Ethiopian Medical Telegram Data Warehouse & Analytics Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Ultralytics YOLOv8](https://img.shields.io/badge/YOLOv8-Computer%20Vision-red.svg)](https://github.com/ultralytics/ultralytics)
[![Dagster](https://img.shields.io/badge/Dagster-Orchestration-purple.svg)](https://dagster.io)
[![dbt](https://img.shields.io/badge/dbt-DuckDB-orange.svg)](https://getdbt.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-green.svg)](https://fastapi.tiangolo.com)

An end-to-end data engineering platform and analytical warehouse for collecting, processing, enriching, orchestrating, and serving Ethiopian medical, pharmaceutical, and cosmetic channel data.

---

## 🏛️ System Architecture

```
+--------------------------+     +--------------------------+     +--------------------------+
|  Telegram Channels       |     |  Data Lake Ingestion     |     |  DuckDB Storage          |
|  - CheMed12              | --> |  - src/scraper.py        | --> |  - raw.telegram_messages |
|  - LobeliaCosmetics      |     |  - JSON & JPG artifacts  |     |  - raw.image_detections  |
|  - tikvahpharma          |     +--------------------------+     +--------------------------+
|  - et_medicine           |                  |                                |
+--------------------------+                  v                                v
                                   +--------------------+            +--------------------------+
                                   |  YOLOv8 Vision     |            |  dbt Transformation      |
                                   |  Enrichment Engine | ---------> |  - stg_messages (view)   |
                                   |  - yolo_enrichment |            |  - stg_image_detections  |
                                   +--------------------+            |  - dim_channels (table)  |
                                                                     |  - fact_post_performance |
                                                                     |  - fact_image_enrichment |
                                                                     +--------------------------+
                                                                                   |
+--------------------------+     +--------------------------+                      |
|  FastAPI Analytical API  | <---|  Dagster Orchestrator    | <--------------------+
|  - /api/channel-perfor.. |     |  - SDAs (Scrape->Load->  |
|  - /api/search/messages  |     |    YOLO->dbt->Quality)   |
|  - /api/image-detections |     +--------------------------+
|  - /api/products/summary |
|  - /api/engagement-trends|
+--------------------------+
```

---

## 🚀 Quick Start Guide

### 1. Installation & Dependencies
```bash
git clone https://github.com/yordanos64/medical-telegram-warehouse.git
cd medical-telegram-warehouse

pip install -r requirements.txt
```

### 2. Full Dagster Pipeline Orchestration
Run all pipeline steps (*Scrape $\rightarrow$ Raw Load $\rightarrow$ YOLO Vision $\rightarrow$ dbt Marts $\rightarrow$ Data Quality Assertions*) via Dagster:
```bash
PYTHONPATH=. dagster asset materialize -m orchestration --select "*"
```

### 3. Launch FastAPI Analytics Gateway
```bash
uvicorn api.main:app --reload --port 8000
```
Interactive API Documentation: `http://localhost:8000/docs`

#### API Endpoints Summary:
- `GET /`: Health check status
- `GET /api/channel-performance`: Channel metrics & engagement breakdown
- `GET /api/search/messages`: Full-text message search query endpoint
- `GET /api/image-detections`: Aggregated YOLO object detection summary
- `GET /api/products/summary`: High-confidence product vision analytics
- `GET /api/engagement-trends`: Leaderboard of top-engaging posts

---

## 🧪 Automated Testing

Execute the complete test suite:
```bash
PYTHONPATH=. pytest -v
```

---

## 📄 Technical Report

For full architectural diagrams, mathematical engagement formulas, dbt model definitions, and empirical test logs, see [REPORT.md](file:///home/yordanos/Documents/medical%20telegram%20warehouse/REPORT.md).
