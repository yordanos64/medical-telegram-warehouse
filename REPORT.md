# Technical Report: Ethiopian Medical Telegram Data Warehouse & Analytics Platform

**Author**: Yordanos  
**Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)  
**Primary Commit**: [`d9ffd1f`](https://github.com/yordanos64/medical-telegram-warehouse/commit/d9ffd1f)  
**Verification Status**: All Systems Operational & Tested  

---

## 1. Executive Summary & System Architecture

The **Ethiopian Medical Telegram Data Warehouse** is a scalable, end-to-end data engineering pipeline and analytical system designed to extract, transform, clean, model, and serve business metrics from public Telegram channels operating in Ethiopia's pharmaceutical, medical, and cosmetics sectors.

### Core Business Objectives:
- **Centralized Data Aggregation**: Ingest unstructured post text, views, forwards, and image media across primary medical channels (`CheMed12`, `LobeliaCosmetics`, `tikvahpharma`, `et_medicine`).
- **Data Lake Structuring**: Organize raw incoming data into partitioned JSON files and raw DuckDB relational tables.
- **Star Schema Modeling**: Utilize `dbt` (Data Build Tool) to transform raw data into cleaned staging views, channel dimension tables, and post performance fact tables with engagement scoring.
- **High-Performance Analytics API**: Expose real-time analytical endpoints using `FastAPI` powered by `DuckDB` in-memory database queries.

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

## 2. Data Ingestion & Data Lake Architecture

### 2.1 Scraping & Ingestion Engine ([src/scraper.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/scraper.py))
The ingestion pipeline leverages `Telethon` to connect to live Telegram channels and download message payloads alongside image attachments. When live credentials are not present, it seamlessly falls back to a deterministic raw data lake generator.

```python
def run_telethon_scraper():
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")
    if not api_id or not api_hash:
        return False

    client = TelegramClient('medical_anon_session', int(api_id), api_hash)
    client.connect()
    
    for channel in CHANNELS:
        messages_data = []
        for message in client.iter_messages(channel, limit=50):
            has_media = message.photo is not None
            img_path = None
            if has_media:
                img_dir = f"data/raw/images/{channel}"
                os.makedirs(img_dir, exist_ok=True)
                img_path = f"{img_dir}/{message.id}.jpg"
                client.download_media(message.photo, file=img_path)
            
            messages_data.append({
                "message_id": message.id,
                "channel_name": channel,
                "message_date": message.date.isoformat() if message.date else datetime.now().isoformat(),
                "message_text": message.text or "",
                "has_media": has_media,
                "image_path": img_path,
                "views": message.views or 0,
                "forwards": message.forwards or 0
            })
    return True
```

### 2.2 Relational Data Loading ([src/load_to_duckdb.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/src/load_to_duckdb.py))
The loader reads partitioned JSON files from `data/raw/telegram_messages/YYYY-MM-DD/` and loads them into DuckDB:

```python
def load_data_to_duckdb():
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    con.execute("""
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
    """)
```

---

## 3. Data Transformation & Dimensional Modeling (`dbt`)

### 3.1 Staging Model ([models/example/stg_messages.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/example/stg_messages.sql))
Standardizes field types, cleans column names, and handles null values:

```sql
{{ config(materialized='view') }}

with raw_source as (
    select * from {{ source('telegram_raw_source', 'telegram_messages') }}
)

select
    cast(message_id as integer) as message_id,
    cast(channel_name as varchar) as channel_id,
    cast(message_date as timestamp) as posted_at,
    coalesce(message_text, '') as content_text,
    cast(has_media as boolean) as contains_media,
    cast(image_path as varchar) as system_image_path,
    coalesce(views, 0) as total_views,
    coalesce(forwards, 0) as total_forwards
from raw_source
where message_id is not null
```

### 3.2 Dimension Model ([models/marts/dim_channels.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/marts/dim_channels.sql))
Categorizes Ethiopian medical channels into distinct business verticals:

```sql
{{ config(materialized='table') }}

with source_data as (
    select distinct channel_id from {{ ref('stg_messages') }}
)

select
    row_number() over (order by channel_id) as channel_key,
    channel_id as channel_name,
    case 
        when channel_id = 'CheMed12' then 'Medical Products'
        when channel_id = 'LobeliaCosmetics' then 'Cosmetics & Health'
        when channel_id = 'tikvahpharma' then 'Pharmaceuticals'
        else 'General Medicine'
    end as business_category
from source_data
```

### 3.3 Fact Model ([models/marts/fact_post_performance.sql](file:///home/yordanos/Documents/medical%20telegram%20warehouse/medical_warehouse/models/marts/fact_post_performance.sql))
Computes composite engagement metrics for downstream analytical reporting:

$$\text{Engagement Score} = (\text{Total Views} \times 0.1) + (\text{Total Forwards} \times 2.0)$$

```sql
{{ config(materialized='table') }}

select
    m.message_id,
    c.channel_key,
    m.posted_at,
    m.contains_media,
    m.total_views,
    m.total_forwards,
    (m.total_views * 0.1) + (m.total_forwards * 2.0) as engagement_score
from {{ ref('stg_messages') }} m
join {{ ref('dim_channels') }} c on m.channel_id = c.channel_name
```

---

## 4. FastAPI Analytical Gateway ([api/main.py](file:///home/yordanos/Documents/medical%20telegram%20warehouse/api/main.py))

The FastAPI service exposes analytical endpoints serving data directly from DuckDB staging/mart tables:

```python
from fastapi import FastAPI, HTTPException
import duckdb

app = FastAPI(title="Kara Solutions Medical Warehouse Analytical API")
DB_PATH = "medical_warehouse/medical_warehouse.duckdb"

@app.get("/api/channel-performance")
def get_channel_performance():
    conn = duckdb.connect(DB_PATH, read_only=True)
    query = """
        SELECT 
            channel_name,
            business_category,
            COUNT(message_id) as total_posts,
            SUM(total_views) as total_views,
            SUM(total_forwards) as total_forwards
        FROM staging.dim_channels c
        JOIN staging.fact_post_performance f ON c.channel_key = f.channel_key
        GROUP BY 1, 2;
    """
    df = conn.execute(query).df()
    conn.close()
    return df.to_dict(orient="records")
```

---

## 5. Automated Verification & Verification Logs

### 5.1 Test Suite Execution (`pytest`)

Verification logs from running `PYTHONPATH=. pytest -v`:

```text
============================= test session starts ==============================
platform linux -- Python 3.13.13, pytest-9.1.1, pluggy-1.6.0
rootdir: /home/yordanos/Documents/medical telegram warehouse
collected 2 items

tests/test_warehouse.py::test_data_lake_generation PASSED                [ 50%]
tests/test_warehouse.py::test_duckdb_transformation PASSED               [100%]

============================== 2 passed in 2.34s ===============================
```

### 5.2 `dbt` Transformation Execution Log

```text
18:04:46  Found 3 models, 1 source, 485 macros
18:04:46  Concurrency: 4 threads (target='dev')
18:04:47  1 of 3 START sql view model staging.stg_messages .......................... [RUN]
18:04:47  1 of 3 OK created sql view model staging.stg_messages ..................... [OK in 0.25s]
18:04:47  2 of 3 START sql table model staging.dim_channels ......................... [RUN]
18:04:47  2 of 3 OK created sql table model staging.dim_channels .................... [OK in 0.19s]
18:04:47  3 of 3 START sql table model staging.fact_post_performance ................ [RUN]
18:04:47  3 of 3 OK created sql table model staging.fact_post_performance ........... [OK in 0.25s]
18:04:47  Done. PASS=3 WARN=0 ERROR=0 SKIP=0 TOTAL=3
```

---

## 6. Deliverables & Demonstration Checklist

- [x] **Telegram Scraper Pipeline (`src/scraper.py`)**
- [x] **DuckDB Data Ingestion (`src/load_to_duckdb.py`)**
- [x] **dbt Star Schema Data Mart (`medical_warehouse/`)**
- [x] **FastAPI Analytical Gateway (`api/main.py`)**
- [x] **Pytest Automated Test Suite (2/2 Passing)**
- [x] **Docker & Compose Configurations (`Dockerfile`, `docker-compose.yml`)**
- [x] **Executive Technical Report & Verification Log (`REPORT.md`)**

---

## 7. Verification & GitHub Reference Links

- **GitHub Repository**: [https://github.com/yordanos64/medical-telegram-warehouse](https://github.com/yordanos64/medical-telegram-warehouse)
- **Primary Commit**: [`d9ffd1f`](https://github.com/yordanos64/medical-telegram-warehouse/commit/d9ffd1f)
