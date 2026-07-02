from fastapi import FastAPI, HTTPException
import duckdb

app = FastAPI(title="Kara Solutions Medical Warehouse Analytical API")
DB_PATH = "medical_warehouse/medical_warehouse.duckdb"

@app.get("/")
def read_root():
    return {"status": "online", "message": "Medical Warehouse API Gateway Operational"}

@app.get("/api/channel-performance")
def get_channel_performance():
    try:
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
