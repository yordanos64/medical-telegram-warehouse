import os
import json
import logging
from datetime import datetime, timedelta

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("logs/scraping.log"), logging.StreamHandler()]
)

CHANNELS = ["CheMed12", "LobeliaCosmetics", "tikvahpharma"]

def generate_mock_data():
    today_str = datetime.now().strftime("%Y-%m-%d")
    msg_dir = f"data/raw/telegram_messages/{today_str}"
    os.makedirs(msg_dir, exist_ok=True)
    
    # Realistic Ethiopian medical and cosmetic channel entries
    sample_texts = {
        "CheMed12": [
            "Amoxicillin 500mg capsules available in stock. Price: 450 ETB per box. Contact @CheMedAdmin.",
            "Paracetamol 500mg tablets manufactured by EPHARM. Bulk discount available for pharmacies.",
            "Surgical masks and nitrile gloves back in stock. High quality protective gear available now."
        ],
        "LobeliaCosmetics": [
            "CeraVe Hydrating Cleanser for normal to dry skin now available! Price: 1800 ETB. Limited stock.",
            "Sunscreen SPF 50+ broad spectrum protection. Protect your skin from UV radiation.",
            "Vitamin C serum for skin brightening and anti-aging effects. Order via DM."
        ],
        "tikvahpharma": [
            "Metformin 850mg tablets for diabetes management. Available across all branches.",
            "Atorvastatin 20mg for cholesterol regulation. Prescription required upon pickup.",
            "Augmentin 625mg tablets imported from Europe. High efficacy antibiotic."
        ]
    }

    for channel in CHANNELS:
        logging.info(f"Generating mock extraction for channel: {channel}")
        channel_data = []
        
        # Create 10 realistic historical messages per channel
        for i in range(1, 11):
            msg_date = (datetime.now() - timedelta(hours=i)).isoformat()
            has_media = (i % 3 == 0) # Simulate visual media every few posts
            img_path = f"data/raw/images/{channel}/{i}.jpg" if has_media else None
            
            if has_media:
                os.makedirs(f"data/raw/images/{channel}", exist_ok=True)
                # Create a tiny mock image placeholder file
                with open(img_path, "w") as f:
                    f.write("mock_image_bytes")

            msg_payload = {
                "message_id": 1000 + i,
                "channel_name": channel,
                "message_date": msg_date,
                "message_text": sample_texts[channel][i % len(sample_texts[channel])],
                "has_media": has_media,
                "image_path": img_path,
                "views": 150 * i + 45,
                "forwards": 2 * i + 1
            }
            channel_data.append(msg_payload)

        json_file_path = os.path.join(msg_dir, f"{channel}.json")
        with open(json_file_path, "w", encoding="utf-8") as f:
            json.dump(channel_data, f, ensure_ascii=False, indent=4)
        
        logging.info(f"Successfully saved {len(channel_data)} mock entries for {channel}")

if __name__ == "__main__":
    generate_mock_data()
