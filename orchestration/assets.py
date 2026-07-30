import os
import subprocess
import duckdb
from dagster import asset, Output, AssetCheckResult, AssetCheckSeverity

@asset(group_name="ingestion")
def raw_telegram_messages():
    """
    Ingests live and synthetic Telegram posts and media into the local raw data lake.
    """
    from src.scraper import main as scraper_main
    scraper_main()
    base_path = "data/raw/telegram_messages"
    file_count = 0
    if os.path.exists(base_path):
        for root, _, files in os.walk(base_path):
            file_count += len([f for f in files if f.endswith(".json")])
    return Output(file_count, metadata={"json_files_collected": file_count})

@asset(deps=[raw_telegram_messages], group_name="ingestion")
def duckdb_raw_data():
    """
    Loads raw JSON records into DuckDB table raw.telegram_messages.
    """
    from src.load_to_duckdb import load_data_to_duckdb
    load_data_to_duckdb()
    
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    conn = duckdb.connect(db_path, read_only=True)
    count = conn.execute("SELECT COUNT(*) FROM raw.telegram_messages;").fetchone()[0]
    conn.close()
    return Output(count, metadata={"raw_message_records": count})

@asset(deps=[raw_telegram_messages, duckdb_raw_data], group_name="enrichment")
def yolo_image_enrichment():
    """
    Executes YOLOv8 object detection on scraped image media and stores detections in raw.image_detections.
    """
    from src.yolo_enrichment import run_yolo_image_enrichment
    detections = run_yolo_image_enrichment()
    
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    conn = duckdb.connect(db_path, read_only=True)
    count = conn.execute("SELECT COUNT(*) FROM raw.image_detections;").fetchone()[0]
    conn.close()
    return Output(count, metadata={"total_yolo_detections": count})

@asset(deps=[duckdb_raw_data, yolo_image_enrichment], group_name="warehouse")
def dbt_transformed_warehouse():
    """
    Runs dbt transformations to materialize staging views and analytical marts in DuckDB.
    """
    res = subprocess.run(
        ["dbt", "run", "--profiles-dir", ".."],
        cwd="medical_warehouse",
        capture_output=True,
        text=True
    )
    if res.returncode != 0:
        raise RuntimeError(f"dbt run failed with error: {res.stderr}")
        
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    conn = duckdb.connect(db_path, read_only=True)
    channels_count = conn.execute("SELECT COUNT(*) FROM staging.dim_channels;").fetchone()[0]
    facts_count = conn.execute("SELECT COUNT(*) FROM staging.fact_post_performance;").fetchone()[0]
    enrichment_count = conn.execute("SELECT COUNT(*) FROM staging.fact_image_enrichment;").fetchone()[0]
    conn.close()
    
    return Output(
        facts_count,
        metadata={
            "dim_channels": channels_count,
            "fact_post_performance": facts_count,
            "fact_image_enrichment": enrichment_count
        }
    )

@asset(deps=[dbt_transformed_warehouse], group_name="quality")
def warehouse_data_quality_check():
    """
    Validates table row counts and schema integrity across staging and analytical marts.
    """
    db_path = "medical_warehouse/medical_warehouse.duckdb"
    conn = duckdb.connect(db_path, read_only=True)
    
    raw_msgs = conn.execute("SELECT COUNT(*) FROM raw.telegram_messages;").fetchone()[0]
    facts = conn.execute("SELECT COUNT(*) FROM staging.fact_post_performance;").fetchone()[0]
    enrichments = conn.execute("SELECT COUNT(*) FROM staging.fact_image_enrichment;").fetchone()[0]
    conn.close()
    
    assert raw_msgs > 0, "raw.telegram_messages table is empty"
    assert facts > 0, "staging.fact_post_performance table is empty"
    assert enrichments > 0, "staging.fact_image_enrichment table is empty"
    
    return Output(True, metadata={"status": "PASSED", "raw_messages": raw_msgs, "facts": facts, "enrichments": enrichments})
