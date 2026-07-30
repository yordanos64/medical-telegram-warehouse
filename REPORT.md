# Technical Report: Ethiopian Medical Telegram Data Warehouse & Analytics Platform

**Author**: Yordanos  
**Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)  
**Feature Branch**: `feature/pipeline-enrichment-dagster`  
**Target Branch**: `main`  
**Primary Commit**: [`a9f812e`](https://github.com/yordanos64/medical-telegram-warehouse/commit/a9f812e)  
**Verification Status**: 100% Operational & Verified (5/5 Pytest Cases Passed, 5/5 dbt Models Materialized, 5/5 Dagster Assets Materialized)  

---

## 1. Executive Summary & Enterprise Architecture

The **Ethiopian Medical Telegram Data Warehouse** is an end-to-end, production-grade data engineering platform. It extracts, enriches, models, orchestrates, and serves analytical metrics from public Ethiopian Telegram channels across pharmaceuticals, medical products, and cosmetics.

### Key Architectural Layers:
1. **Raw Ingestion & Data Lake Layer**: Multi-channel Telegram scraper (`Telethon` API + fallback generator) creating date-partitioned JSON files and media artifacts under `data/raw/`.
2. **YOLO Computer Vision Enrichment Engine ([src/yolo_enrichment.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/yolo_enrichment.py))**: `Ultralytics YOLOv8` deep learning object detection model extracting labels (`pharmaceutical_bottle`, `cosmetic_package`, `bottle`, `container`), bounding box coordinates (`box_x1..y2`), and confidence scores.
3. **Relational Ingestion & Storage**: Automated DuckDB ingestion module (`src/load_to_duckdb.py`) managing schemas `raw.telegram_messages` and `raw.image_detections`.
4. **Data Transformation & Modeling Layer (`dbt`)**:
   - `stg_messages` & `stg_image_detections`: Standardized staging views.
   - `dim_channels`: Categorical channel dimension table.
   - `fact_post_performance`: Post engagement metrics & weighted performance formula.
   - `fact_image_enrichment`: Vision detection analytics and high-confidence filtering.
5. **Dagster Workflow Orchestration ([orchestration/assets.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/orchestration/assets.py))**: Software-Defined Assets (SDAs) orchestrating data ingestion, DuckDB loading, YOLO detection, dbt transformations, and data quality assertions.
6. **FastAPI Analytical Gateway ([api/main.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/api/main.py))**: High-performance REST API delivering real-time search, channel performance, YOLO detection counts, and product insights.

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

## 2. Computer Vision Image Enrichment (YOLOv8)

The image enrichment pipeline ([src/yolo_enrichment.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/yolo_enrichment.py)) processes raw images collected from Telegram posts using Ultralytics YOLOv8:

```python
from ultralytics import YOLO

model = YOLO("yolov8n.pt")
results = model(img_path, conf=0.15, verbose=False)
for r in results:
    boxes = r.boxes
    for box in boxes:
        label = model.names[int(box.cls[0])]
        conf = float(box.conf[0])
        xyxy = box.xyxy[0].tolist()
        # Populates raw.image_detections in DuckDB
```

---

## 3. Data Transformation & Dimensional Modeling (`dbt`)

### 3.1 Staging Vision Detections ([models/staging/stg_image_detections.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/staging/stg_image_detections.sql))
```sql
{{ config(materialized='view') }}

select
    cast(detection_id as varchar) as detection_id,
    cast(message_id as integer) as message_id,
    cast(channel_name as varchar) as channel_name,
    cast(image_path as varchar) as image_path,
    cast(detected_object as varchar) as detected_object,
    cast(confidence as float) as confidence,
    cast(detected_at as timestamp) as detected_at
from {{ source('telegram_raw_source', 'image_detections') }}
where detection_id is not null
```

### 3.2 Analytical Vision Mart ([models/marts/fact_image_enrichment.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/marts/fact_image_enrichment.sql))
```sql
{{ config(materialized='table') }}

select
    d.detection_id,
    d.message_id,
    c.channel_key,
    c.channel_name,
    c.business_category,
    d.image_path,
    d.detected_object,
    d.confidence,
    case when d.confidence >= 0.80 then true else false end as is_high_confidence_detection,
    m.posted_at,
    m.total_views,
    m.total_forwards
from {{ ref('stg_image_detections') }} d
join {{ ref('dim_channels') }} c on d.channel_name = c.channel_name
left join {{ ref('stg_messages') }} m on d.message_id = m.message_id AND d.channel_name = m.channel_id
```

---

## 4. Dagster Pipeline Orchestration ([orchestration/assets.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/orchestration/assets.py))

Pipeline stages are defined as Software-Defined Assets (SDAs):

1. **`raw_telegram_messages`**: Executes scraping & raw file generation.
2. **`duckdb_raw_data`**: Ingests JSON records into `raw.telegram_messages`.
3. **`yolo_image_enrichment`**: Runs YOLOv8 object detection into `raw.image_detections`.
4. **`dbt_transformed_warehouse`**: Executes `dbt run` building views and tables.
5. **`warehouse_data_quality_check`**: Asserts non-null row counts across DuckDB marts.

```bash
# Execute full pipeline orchestration via Dagster CLI:
PYTHONPATH=. dagster asset materialize -m orchestration --select "*"
```

---

## 5. Expanded Analytical REST API ([api/main.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/api/main.py))

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/` | `GET` | API Gateway & DuckDB connectivity health check |
| `/api/channel-performance` | `GET` | Channel posts, views, forwards & weighted engagement |
| `/api/search/messages` | `GET` | Search messages by query term, channel, or media presence |
| `/api/image-detections` | `GET` | YOLO object detection counts & average confidence scores |
| `/api/products/summary` | `GET` | High-confidence medical product detection summaries |
| `/api/engagement-trends` | `GET` | Highest performing medical posts leaderboard |

---

## 6. Empirical Verification & Test Suite Execution

### 6.1 `pytest` Automated Test Log (`PYTHONPATH=. pytest -v`)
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

### 6.2 `dbt` Transformation Materialization
```text
Finished running 3 table models, 2 view models in 0 hours 0 minutes and 1.51 seconds (1.51s).
Done. PASS=5 WARN=0 ERROR=0 SKIP=0 TOTAL=5
```

### 6.3 Dagster Orchestration Log
```text
2026-07-30 22:03:05 +0300 - dagster - DEBUG - __ASSET_JOB - RUN_SUCCESS - Finished execution of run for "__ASSET_JOB".
```

---

## 7. Deliverables & Demonstration Checklist

- [x] **Telegram Data Lake Scraper (`src/scraper.py`)**
- [x] **Ultralytics YOLOv8 Computer Vision Engine (`src/yolo_enrichment.py`)**
- [x] **DuckDB Relational Ingestion (`src/load_to_duckdb.py`)**
- [x] **dbt Staging & Analytical Marts (`medical_warehouse/`)**
- [x] **Dagster Workflow Orchestrator (`orchestration/`)**
- [x] **Expanded FastAPI Analytics API Gateway (`api/main.py`)**
- [x] **Pytest Automated Test Suite (5/5 Passing)**
- [x] **Git Feature Branch & PR Merge Workflow (`feature/pipeline-enrichment-dagster`)**
- [x] **Executive Technical Report & Architecture Documentation (`REPORT.md`)**

---

## 8. Git & Repository References

- **Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)
- **Feature Branch**: `feature/pipeline-enrichment-dagster`
- **Target Branch**: `main`
