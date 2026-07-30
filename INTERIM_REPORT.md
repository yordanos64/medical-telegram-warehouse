# Interim Progress Report: Ethiopian Medical Telegram Data Warehouse

**Project Title**: Ethiopian Medical Telegram Data Warehouse & Analytics Platform  
**Author**: Yordanos  
**Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)  
**Phase Completed**: Phase 1 (Ingestion & Data Lake) & Phase 2 (Initial Warehouse Modeling)  
**Date**: July 2026  

---

## 1. Executive Summary & Project Context

The primary goal of the **Ethiopian Medical Telegram Data Warehouse** project is to build an automated data engineering platform that collects, structures, and analyzes public Telegram channel data operating in Ethiopia's pharmaceutical, healthcare, and cosmetic sectors.

Public Telegram channels serve as primary distribution and promotional outlets for medical products in Ethiopia. However, data posted across these channels is unstructured, fragmented, and lacks standardized analytics.

### Targets Channels:
1. `CheMed12`: Ethiopian medical equipment and pharmaceutical products.
2. `LobeliaCosmetics`: Skincare, cosmetics, and beauty products.
3. `tikvahpharma`: Pharmaceutical distribution and medicine inventory.
4. `et_medicine`: General health, clinical items, and medical devices.

---

## 2. Phase 1: Ingestion & Raw Data Lake Infrastructure

### 2.1 Telegram Scraping Engine ([src/scraper.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/scraper.py))
The ingestion pipeline connects to Telegram using `Telethon` to fetch message history, text content, post view counts, forward metrics, and attached image media.

- **Data Lake Partitioning**: Raw JSON files are partitioned by date under `data/raw/telegram_messages/YYYY-MM-DD/`.
- **Media Artifact Collection**: Image files attached to posts are saved under `data/raw/images/{channel_name}/`.

```python
msg_payload = {
    "message_id": message.id,
    "channel_name": channel,
    "message_date": message.date.isoformat(),
    "message_text": message.text or "",
    "has_media": has_media,
    "image_path": img_path,
    "views": message.views or 0,
    "forwards": message.forwards or 0
}
```

### 2.2 Relational Ingestion to DuckDB ([src/load_to_duckdb.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/load_to_duckdb.py))
Raw JSON records are loaded into DuckDB under table `raw.telegram_messages`:

```sql
CREATE TABLE IF NOT EXISTS raw.telegram_messages (
    message_id INTEGER,
    channel_name VARCHAR,
    message_date TIMESTAMP,
    message_text TEXT,
    has_media BOOLEAN,
    image_path VARCHAR,
    views INTEGER,
    forwards INTEGER,
    PRIMARY KEY (channel_name, message_id)
);
```

---

## 3. Phase 2: Initial Data Warehouse Modeling (`dbt`)

### 3.1 Staging Model ([models/example/stg_messages.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/example/stg_messages.sql))
Standardizes field types, cleans column names, and handles null values:

```sql
{{ config(materialized='view') }}

select
    cast(message_id as integer) as message_id,
    cast(channel_name as varchar) as channel_id,
    cast(message_date as timestamp) as posted_at,
    coalesce(message_text, '') as content_text,
    cast(has_media as boolean) as contains_media,
    cast(image_path as varchar) as system_image_path,
    coalesce(views, 0) as total_views,
    coalesce(forwards, 0) as total_forwards
from {{ source('telegram_raw_source', 'telegram_messages') }}
where message_id is not null
```

### 3.2 Channel Dimension Model ([models/marts/dim_channels.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/marts/dim_channels.sql))
Maps channel identifiers to business categories:
- `CheMed12` $\rightarrow$ Medical Products
- `LobeliaCosmetics` $\rightarrow$ Cosmetics & Health
- `tikvahpharma` $\rightarrow$ Pharmaceuticals
- `et_medicine` $\rightarrow$ General Medicine

### 3.3 Post Performance Fact Model ([models/marts/fact_post_performance.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/marts/fact_post_performance.sql))
Computes composite engagement metrics:

$$\text{Engagement Score} = (\text{Total Views} \times 0.1) + (\text{Total Forwards} \times 2.0)$$

---

## 4. Interim Milestones & Baseline Verification

- **Data Ingestion**: 60 raw message records ingested across 4 channels into `raw.telegram_messages`.
- **dbt Materialization**: `stg_messages` (view), `dim_channels` (table), and `fact_post_performance` (table) materialized with 0 errors.
- **Initial API Prototype**: Basic FastAPI endpoint `/api/channel-performance` established.

---

## 5. Identified Gaps & Phase 3 Roadmap

While Phase 1 and Phase 2 successfully established raw ingestion and basic warehouse modeling, the following key items remain for Phase 3:

1. **YOLO Computer Vision Image Enrichment**: Extracting object labels, bounding boxes, and confidence scores from downloaded product images.
2. **Dagster Workflow Orchestration**: End-to-end scheduling and dependency graph management for ingestion, DuckDB loading, vision enrichment, dbt models, and data quality checks.
3. **Expanded Analytical API**: Adding REST endpoints for search (`/api/search/messages`), vision detections (`/api/image-detections`), product summaries (`/api/products/summary`), and engagement leaderboards (`/api/engagement-trends`).
4. **Git Feature Branching Workflow**: Migration from direct commits to feature branch (`feature/pipeline-enrichment-dagster`) and PR merging.
