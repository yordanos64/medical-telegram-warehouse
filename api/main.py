from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
import duckdb
from api.schemas import (
    HealthStatus,
    ChannelPerformance,
    MessageSearchResult,
    ImageDetectionSummary,
    MedicalProductInsight,
    EngagementTrend
)

app = FastAPI(
    title="Kara Solutions Ethiopian Medical Warehouse Analytics API Gateway",
    description="High-performance analytical REST API for medical Telegram data lake, dbt models, and YOLO vision enrichment metrics.",
    version="2.0.0"
)

DB_PATH = "medical_warehouse/medical_warehouse.duckdb"

def get_db_connection():
    try:
        return duckdb.connect(DB_PATH, read_only=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

@app.get("/", response_model=HealthStatus)
def read_root():
    """Health check endpoint indicating operational status of API gateway and DuckDB warehouse."""
    conn = get_db_connection()
    tables = [t[0] for t in conn.execute("SHOW TABLES;").fetchall()]
    conn.close()
    return {
        "status": "online",
        "message": "Ethiopian Medical Warehouse Analytical Gateway Operational",
        "database": f"DuckDB ({len(tables)} tables materialized)"
    }

@app.get("/api/channel-performance", response_model=List[ChannelPerformance])
def get_channel_performance():
    """Returns aggregated channel posts, views, forwards, and average engagement scores."""
    conn = get_db_connection()
    query = """
        SELECT 
            c.channel_name,
            c.business_category,
            COUNT(f.message_id) as total_posts,
            COALESCE(SUM(f.total_views), 0) as total_views,
            COALESCE(SUM(f.total_forwards), 0) as total_forwards,
            ROUND(COALESCE(AVG(f.engagement_score), 0.0), 2) as avg_engagement
        FROM staging.dim_channels c
        LEFT JOIN staging.fact_post_performance f ON c.channel_key = f.channel_key
        GROUP BY 1, 2
        ORDER BY total_views DESC;
    """
    try:
        df = conn.execute(query).df()
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/search/messages", response_model=List[MessageSearchResult])
def search_messages(
    q: Optional[str] = Query(None, description="Search keyword in message content"),
    channel: Optional[str] = Query(None, description="Filter by channel name"),
    has_media: Optional[bool] = Query(None, description="Filter messages containing image media"),
    limit: int = Query(20, ge=1, le=100)
):
    """Full-text search endpoint across ingested raw and staging medical messages."""
    conn = get_db_connection()
    conditions = ["1=1"]
    params = []

    if q:
        conditions.append("LOWER(content_text) LIKE ?")
        params.append(f"%{q.lower()}%")
    if channel:
        conditions.append("channel_id = ?")
        params.append(channel)
    if has_media is not None:
        conditions.append("contains_media = ?")
        params.append(has_media)

    where_clause = " AND ".join(conditions)
    query = f"""
        SELECT 
            message_id,
            channel_id,
            posted_at,
            content_text,
            contains_media,
            total_views,
            total_forwards
        FROM staging.stg_messages
        WHERE {where_clause}
        ORDER BY posted_at DESC
        LIMIT {limit};
    """
    try:
        df = conn.execute(query, params).df()
        df["posted_at"] = df["posted_at"].astype(str)
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/image-detections", response_model=List[ImageDetectionSummary])
def get_image_detections():
    """Aggregated YOLO object detections with confidence scores and channel distribution."""
    conn = get_db_connection()
    query = """
        SELECT 
            detected_object,
            COUNT(detection_id) as total_detections,
            ROUND(AVG(confidence), 4) as avg_confidence,
            ARRAY_AGG(DISTINCT channel_name) as channels
        FROM staging.stg_image_detections
        GROUP BY 1
        ORDER BY total_detections DESC;
    """
    try:
        df = conn.execute(query).df()
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/products/summary", response_model=List[MedicalProductInsight])
def get_medical_product_insights():
    """Aggregates high-confidence YOLO object detection insights across medical channel categories."""
    conn = get_db_connection()
    query = """
        SELECT 
            channel_name,
            business_category,
            COUNT(detection_id) as detected_products,
            ROUND(AVG(CASE WHEN is_high_confidence_detection THEN 1.0 ELSE 0.0 END), 2) as high_confidence_rate
        FROM staging.fact_image_enrichment
        GROUP BY 1, 2
        ORDER BY detected_products DESC;
    """
    try:
        df = conn.execute(query).df()
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/engagement-trends", response_model=List[EngagementTrend])
def get_engagement_trends(limit: int = Query(10, ge=1, le=50)):
    """Returns top performing medical posts ranked by engagement score."""
    conn = get_db_connection()
    query = f"""
        SELECT 
            m.message_id,
            m.channel_id,
            m.posted_at,
            m.content_text,
            m.total_views,
            m.total_forwards,
            ROUND(f.engagement_score, 2) as engagement_score
        FROM staging.fact_post_performance f
        JOIN staging.stg_messages m ON f.message_id = m.message_id AND f.channel_key = (
            SELECT channel_key FROM staging.dim_channels WHERE channel_name = m.channel_id
        )
        ORDER BY f.engagement_score DESC
        LIMIT {limit};
    """
    try:
        df = conn.execute(query).df()
        df["posted_at"] = df["posted_at"].astype(str)
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
