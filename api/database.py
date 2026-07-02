import duckdb

DB_PATH = "medical_warehouse/medical_warehouse.duckdb"

def get_db_connection():
    # Connects in read-only mode so the web server can run alongside dbt safely
    return duckdb.connect(DB_PATH, read_only=True)
