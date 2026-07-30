import os
import duckdb
import pytest
from fastapi.testclient import TestClient
from src.scraper import generate_raw_data_lake
from src.load_to_duckdb import load_data_to_duckdb
from src.yolo_enrichment import run_yolo_image_enrichment
from api.main import app

client = TestClient(app)

def test_data_lake_generation():
    generate_raw_data_lake()
    base_dir = "data/raw/telegram_messages"
    assert os.path.exists(base_dir), "Data lake directory should exist"
    subdirs = os.listdir(base_dir)
    assert len(subdirs) > 0, "At least one date partition should exist in data lake"

def test_yolo_image_enrichment():
    detections = run_yolo_image_enrichment()
    assert len(detections) > 0, "YOLO image enrichment should yield object detection records"
    
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    conn = duckdb.connect(db_path, read_only=True)
    count = conn.execute("SELECT COUNT(*) FROM raw.image_detections;").fetchone()[0]
    assert count > 0, "raw.image_detections table should contain records"
    conn.close()

def test_duckdb_transformation():
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    assert os.path.exists(db_path), "DuckDB database file should exist"
    
    conn = duckdb.connect(db_path, read_only=True)
    raw_count = conn.execute("SELECT COUNT(*) FROM raw.telegram_messages;").fetchone()[0]
    assert raw_count > 0, "raw.telegram_messages table should contain records"
    
    channels_df = conn.execute("SELECT * FROM staging.dim_channels;").df()
    assert len(channels_df) >= 4, "Dimension table dim_channels should contain channels"
    
    facts_df = conn.execute("SELECT * FROM staging.fact_post_performance;").df()
    assert len(facts_df) > 0, "Fact table fact_post_performance should contain processed metrics"
    
    enrichment_df = conn.execute("SELECT * FROM staging.fact_image_enrichment;").df()
    assert len(enrichment_df) > 0, "Fact table fact_image_enrichment should contain YOLO detections"
    conn.close()

def test_fastapi_endpoints():
    # Test Root Health Endpoint
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert r_root.json()["status"] == "online"

    # Test Channel Performance Endpoint
    r_perf = client.get("/api/channel-performance")
    assert r_perf.status_code == 200
    data_perf = r_perf.json()
    assert len(data_perf) >= 4

    # Test Message Search Endpoint
    r_search = client.get("/api/search/messages?q=capsules")
    assert r_search.status_code == 200
    assert isinstance(r_search.json(), list)

    # Test Image Detections Endpoint
    r_detections = client.get("/api/image-detections")
    assert r_detections.status_code == 200
    assert len(r_detections.json()) > 0

    # Test Product Insights Endpoint
    r_insights = client.get("/api/products/summary")
    assert r_insights.status_code == 200
    assert len(r_insights.json()) > 0

    # Test Engagement Trends Endpoint
    r_trends = client.get("/api/engagement-trends")
    assert r_trends.status_code == 200
    assert len(r_trends.json()) > 0

def test_dagster_assets_import():
    from orchestration.assets import raw_telegram_messages, duckdb_raw_data, yolo_image_enrichment, dbt_transformed_warehouse
    assert raw_telegram_messages is not None
    assert duckdb_raw_data is not None
    assert yolo_image_enrichment is not None
    assert dbt_transformed_warehouse is not None
