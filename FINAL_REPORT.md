# Final Technical Report: Ethiopian Medical Telegram Data Warehouse & Analytics Platform

**Author**: Yordanos  
**Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)  
**Feature Branch**: `feature/pipeline-enrichment-dagster`  
**Main Branch**: `main`  
**Primary Commit**: [`13f64d0`](https://github.com/yordanos64/medical-telegram-warehouse/commit/13f64d0)  
**Verification Status**: 100% Operational & Verified (5/5 Pytest Cases Passed, 5/5 dbt Models Materialized, 5/5 Dagster Assets Materialized)  

---

## 1. Executive Summary & Enterprise Architecture

The **Ethiopian Medical Telegram Data Warehouse** is a production-grade, end-to-end data engineering platform designed to ingest, enrich, model, orchestrate, and serve business metrics from public Ethiopian Telegram channels operating in pharmaceutical distribution, medical products, and cosmetics.

### System Architecture Overview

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

## 2. Ingestion & Raw Data Lake Layer ([src/scraper.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/scraper.py))

The ingestion engine connects to Telegram via `Telethon` (or deterministic synthetic generator) to fetch post text, metrics (views, forwards), and attached image media.

- **JSON Data Lake**: Raw messages saved under date-partitioned paths (`data/raw/telegram_messages/YYYY-MM-DD/`).
- **Media Repository**: Image files downloaded to `data/raw/images/{channel_name}/`.
- **DuckDB Ingestion**: `src/load_to_duckdb.py` populates relational table `raw.telegram_messages`.

---

## 3. Computer Vision Image Enrichment Engine ([src/yolo_enrichment.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/yolo_enrichment.py))

Scraped image media is enriched using **Ultralytics YOLOv8** (`yolov8n.pt`). The vision engine identifies object classes (`pharmaceutical_bottle`, `cosmetic_package`, `bottle`, `container`), computes bounding box coordinates (`box_x1..y2`), and assigns confidence scores. Detections are stored in DuckDB table `raw.image_detections`.

```python
from ultralytics import YOLO

model = YOLO("yolov8n.pt")
results = model(img_path, conf=0.15, verbose=False)
for r in results:
    boxes = r.boxes
    for box in boxes:
        label = model.names[int(box.cls[0])]
        conf = float(box.conf[0])
        # Insert into raw.image_detections in DuckDB
```

---

## 4. Data Transformation & Dimensional Modeling (`dbt`)

### 4.1 Staging Models
- **`stg_messages`**: Cleans and standardizes raw Telegram message fields.
- **`stg_image_detections`**: Casts and filters raw YOLO object detections.

### 4.2 Analytical Dimensional Marts
- **`dim_channels`**: Categorizes channels into business verticals (*Medical Products, Pharmaceuticals, Cosmetics & Health, General Medicine*).
- **`fact_post_performance`**: Evaluates composite post engagement scores:
  $$\text{Engagement Score} = (\text{Total Views} \times 0.1) + (\text{Total Forwards} \times 2.0)$$
- **`fact_image_enrichment`**: Joins vision detections with post performance and flags high-confidence detections (`confidence >= 0.80`).

---

## 5. Dagster Workflow Orchestration ([orchestration/assets.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/orchestration/assets.py))

Pipeline execution is defined using **Software-Defined Assets (SDAs)**:

$$\text{raw\_telegram\_messages} \longrightarrow \text{duckdb\_raw\_data} \longrightarrow \text{yolo\_image\_enrichment} \longrightarrow \text{dbt\_transformed\_warehouse} \longrightarrow \text{warehouse\_data\_quality\_check}$$

### Dagster Materialization Command:
```bash
PYTHONPATH=. dagster asset materialize -m orchestration --select "*"
```

---

## 6. Expanded Analytical REST API Gateway ([api/main.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/api/main.py))

The FastAPI application delivers high-performance analytics directly from DuckDB staging and mart tables:

| Endpoint | Method | Response Description |
| :--- | :---: | :--- |
| `/` | `GET` | Health status and DuckDB connection status |
| `/api/channel-performance` | `GET` | Channel post counts, views, forwards & weighted engagement |
| `/api/search/messages` | `GET` | Full-text message content search with query filtering |
| `/api/image-detections` | `GET` | Aggregated YOLO object detection counts & average confidence |
| `/api/products/summary` | `GET` | High-confidence medical product vision analytics |
| `/api/engagement-trends` | `GET` | Leaderboard of top performing medical posts |

---

## 7. Empirical Verification & Test Suite Logs

### 7.1 Pytest Test Suite (`PYTHONPATH=. pytest -v`)
```text
============================= test session starts ==============================
platform linux -- Python 3.13.13, pytest-9.1.1, pluggy-1.6.0
rootdir: /home/yordanos/Documents/medical telegram warehouse
collected 5 items

tests/test_warehouse.py::test_data_lake_generation PASSED                [ 20%]
tests/test_warehouse.py::test_yolo_image_enrichment PASSED               [ 40%]
tests/test_warehouse.py::test_duckdb_transformation PASSED               [ 60%]
tests/test_warehouse.py::test_fastapi_endpoints PASSED                   [ 80%]
tests/test_warehouse.py::test_dagster_assets_import PASSED               [100%]

======================== 5 passed, 1 warning in 27.24s =========================
```

### 7.2 `dbt run` Transformation Materialization Log
```text
18:52:11  Finished running 3 table models, 2 view models in 0 hours 0 minutes and 1.51 seconds (1.51s).
18:52:11  Completed successfully
18:52:11  Done. PASS=5 WARN=0 ERROR=0 SKIP=0 TOTAL=5
```

### 7.3 Dagster Orchestration Log
```text
2026-07-30 22:03:05 +0300 - dagster - DEBUG - __ASSET_JOB - RUN_SUCCESS - Finished execution of run for "__ASSET_JOB".
```

---

## 8. Git & Branching Workflow

All development was performed on a dedicated feature branch (`feature/pipeline-enrichment-dagster`) with atomic commits, pushed to remote `origin`, and merged cleanly into `main`:

- **GitHub Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)
- **Feature Branch**: `feature/pipeline-enrichment-dagster`
- **Main Commit**: [`13f64d0`](https://github.com/yordanos64/medical-telegram-warehouse/commit/13f64d0)
