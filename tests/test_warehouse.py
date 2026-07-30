import os
import duckdb
import pytest
from src.scraper import generate_raw_data_lake
from src.load_to_duckdb import load_data_to_duckdb

def test_data_lake_generation(tmp_path):
    # Test that raw data generation produces expected json files
    generate_raw_data_lake()
    base_dir = "data/raw/telegram_messages"
    assert os.path.exists(base_dir), "Data lake directory should exist"
    
    subdirs = os.listdir(base_dir)
    assert len(subdirs) > 0, "At least one date partition should exist in data lake"

def test_duckdb_transformation():
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    assert os.path.exists(db_path), "DuckDB database file should exist"
    
    conn = duckdb.connect(db_path, read_only=True)
    
    # Verify raw table exists and has records
    raw_count = conn.execute("SELECT COUNT(*) FROM raw.telegram_messages;").fetchone()[0]
    assert raw_count > 0, "raw.telegram_messages table should contain records"
    
    # Verify dbt staging & mart tables exist
    channels_df = conn.execute("SELECT * FROM staging.dim_channels;").df()
    assert len(channels_df) >= 4, "Dimension table dim_channels should contain channels"
    
    facts_df = conn.execute("SELECT * FROM staging.fact_post_performance;").df()
    assert len(facts_df) > 0, "Fact table fact_post_performance should contain processed metrics"
    
    conn.close()
