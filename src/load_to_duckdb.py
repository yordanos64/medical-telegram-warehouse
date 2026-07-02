import os
import json
import duckdb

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
    
    base_path = "data/raw/telegram_messages"
    if not os.path.exists(base_path):
        print("Data lake folder empty. Run src/scraper.py first.")
        return

    for date_folder in os.listdir(base_path):
        folder_path = os.path.join(base_path, date_folder)
        if os.path.isdir(folder_path):
            for file_name in os.listdir(folder_path):
                if file_name.endswith(".json"):
                    with open(os.path.join(folder_path, file_name), "r", encoding="utf-8") as f:
                        records = json.load(f)
                    
                    for r in records:
                        con.execute("""
                            INSERT OR REPLACE INTO raw.telegram_messages 
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                        """, (r['message_id'], r['channel_name'], r['message_date'], 
                              r['message_text'], r['has_media'], r['image_path'], 
                              r['views'], r['forwards']))
                    
                    print(f"Loaded {len(records)} entries from {file_name} into raw.telegram_messages.")
    con.close()

if __name__ == "__main__":
    load_data_to_duckdb()
