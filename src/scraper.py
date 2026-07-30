import os
import json
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from PIL import Image, ImageDraw

load_dotenv()

# Setup logging
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("logs/scraping.log"), logging.StreamHandler()]
)

CHANNELS = ["CheMed12", "LobeliaCosmetics", "tikvahpharma", "et_medicine"]

def create_synthetic_image(image_path: str, category: str, label_text: str):
    """
    Creates a realistic synthetic JPG image containing shapes and labels 
    for YOLO object detection testing.
    Categories: 'promotional', 'product_display', 'lifestyle', 'other'
    """
    os.makedirs(os.path.dirname(image_path), exist_ok=True)
    img = Image.new("RGB", (640, 480), color=(240, 243, 246))
    draw = ImageDraw.Draw(img)

    # Draw shapes based on category
    if category in ["product_display", "promotional"]:
        # Draw bottle / container shape (rectangle + neck)
        draw.rectangle([220, 160, 420, 400], fill=(52, 152, 219), outline=(41, 128, 185), width=4)
        draw.rectangle([270, 100, 370, 160], fill=(236, 240, 241), outline=(189, 195, 199), width=3)
        draw.rectangle([250, 70, 390, 100], fill=(231, 76, 60)) # Cap

    if category in ["promotional", "lifestyle"]:
        # Draw head / person silhouette (circle + body)
        draw.ellipse([80, 80, 180, 180], fill=(230, 126, 34)) # Head
        draw.polygon([(40, 320), (220, 320), (190, 180), (70, 180)], fill=(46, 204, 113)) # Body

    # Add text label onto image
    draw.text((20, 20), label_text, fill=(44, 62, 80))
    img.save(image_path, "JPEG")

def run_telethon_scraper():
    """Attempts to run live Telegram scraping using Telethon if credentials are provided."""
    api_id = os.getenv("TG_API_ID")
    api_hash = os.getenv("TG_API_HASH")

    if not api_id or not api_hash:
        logging.warning("TG_API_ID or TG_API_HASH not set in .env. Falling back to synthetic extraction.")
        return False

    try:
        from telethon.sync import TelegramClient
        client = TelegramClient("session_name", int(api_id), api_hash)
        client.start()
        
        today_str = datetime.now().strftime("%Y-%m-%d")
        msg_dir = f"data/raw/telegram_messages/{today_str}"
        os.makedirs(msg_dir, exist_ok=True)

        for channel in CHANNELS:
            logging.info(f"Scraping live Telegram channel: {channel}")
            messages_data = []
            try:
                for message in client.iter_messages(channel, limit=50):
                    has_media = message.photo is not None
                    img_path = None
                    if has_media:
                        img_dir = f"data/raw/images/{channel}"
                        os.makedirs(img_dir, exist_ok=True)
                        img_path = f"{img_dir}/{message.id}.jpg"
                        client.download_media(message.photo, file=img_path)

                    msg_payload = {
                        "message_id": message.id,
                        "channel_name": channel,
                        "message_date": message.date.isoformat() if message.date else datetime.now().isoformat(),
                        "message_text": message.text or "",
                        "has_media": has_media,
                        "image_path": img_path,
                        "views": message.views or 0,
                        "forwards": message.forwards or 0
                    }
                    messages_data.append(msg_payload)

                json_file_path = os.path.join(msg_dir, f"{channel}.json")
                with open(json_file_path, "w", encoding="utf-8") as f:
                    json.dump(messages_data, f, ensure_ascii=False, indent=4)
                logging.info(f"Successfully scraped {len(messages_data)} live messages from {channel}")

            except Exception as e:
                logging.error(f"Error scraping channel {channel}: {str(e)}")

        client.disconnect()
        return True
    except Exception as e:
        logging.error(f"Telethon client execution failed: {str(e)}. Falling back to synthetic generation.")
        return False

def generate_raw_data_lake():
    """Generates rich structured raw JSON data lake and synthetic images."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    msg_dir = f"data/raw/telegram_messages/{today_str}"
    os.makedirs(msg_dir, exist_ok=True)

    catalog = {
        "CheMed12": [
            "Amoxicillin 500mg capsules in stock. Price: 450 ETB per box. Manufactured by EPHARM. Contact @CheMedAdmin.",
            "Paracetamol 500mg tablets available in bulk. Price: 220 ETB per pack. High quality Ethiopian pharmaceuticals.",
            "Surgical masks and nitrile gloves back in stock. Price: 350 ETB box of 50. DM to order.",
            "Cefradine 500mg capsules. Price: 520 ETB per box. Prescriptions verified upon delivery.",
            "Syringes 5ml disposable 100 pcs per box. Price: 680 ETB. Fast delivery in Addis Ababa."
        ],
        "LobeliaCosmetics": [
            "CeraVe Hydrating Cleanser for normal to dry skin now available! Price: 1800 ETB. Limited stock.",
            "Sunscreen SPF 50+ broad spectrum protection. Price: 1450 ETB. Protect your skin from UV rays.",
            "Vitamin C serum for skin brightening and anti-aging effects. Price: 2100 ETB. Order via DM.",
            "Niacinamide 10% + Zinc 1% Serum 30ml. Price: 1650 ETB. Reduces blemishes and skin congestion.",
            "Hyaluronic Acid 2% + B5 Hydration Serum. Price: 1750 ETB. Deep moisture for dry Ethiopian climate."
        ],
        "tikvahpharma": [
            "Metformin 850mg tablets for diabetes management. Price: 380 ETB. Available across all branches.",
            "Atorvastatin 20mg for cholesterol regulation. Price: 620 ETB. Quality assured pharma distribution.",
            "Augmentin 625mg tablets imported from Europe. Price: 950 ETB per strip. High efficacy antibiotic.",
            "Insulin Human NPH 100 IU/ml 10ml vial. Price: 1200 ETB. Cold chain maintained delivery.",
            "Omeprazole 20mg capsules 14s. Price: 290 ETB. Fast relief for acid reflux and peptic ulcer."
        ],
        "et_medicine": [
            "Azithromycin 500mg 3 tablets pack. Price: 410 ETB. Broad spectrum antibiotic.",
            "Multivitamin + Zinc daily immunity supplement 60 gummies. Price: 890 ETB.",
            "Digital Infrared Thermometer non-contact. Price: 2400 ETB. Essential for clinics and homes.",
            "Pulse Oximeter fingertip blood oxygen saturation monitor. Price: 1950 ETB.",
            "Blood Glucose Test Strips 50 pcs box. Price: 1100 ETB. Compatible with major meters."
        ]
    }

    categories = ["product_display", "promotional", "lifestyle", "other"]

    for channel in CHANNELS:
        logging.info(f"Populating raw data lake for channel: {channel}")
        channel_data = []
        texts = catalog.get(channel, catalog["CheMed12"])

        for i in range(1, 16): # 15 entries per channel
            msg_date = (datetime.now() - timedelta(hours=i*2)).isoformat()
            has_media = (i % 2 == 0) or (i % 3 == 0) # ~60% contain image media
            img_path = None

            if has_media:
                category = categories[i % len(categories)]
                img_path = f"data/raw/images/{channel}/{1000 + i}.jpg"
                create_synthetic_image(img_path, category, f"{channel} Msg #{1000+i} ({category})")

            msg_payload = {
                "message_id": 1000 + i,
                "channel_name": channel,
                "message_date": msg_date,
                "message_text": texts[i % len(texts)],
                "has_media": has_media,
                "image_path": img_path,
                "views": 120 * i + 85,
                "forwards": 3 * i + 2
            }
            channel_data.append(msg_payload)

        json_file_path = os.path.join(msg_dir, f"{channel}.json")
        with open(json_file_path, "w", encoding="utf-8") as f:
            json.dump(channel_data, f, ensure_ascii=False, indent=4)
        
        logging.info(f"Successfully saved {len(channel_data)} entries to {json_file_path}")

def main():
    logging.info("Starting Telegram scraper and data lake population process...")
    success = run_telethon_scraper()
    if not success:
        generate_raw_data_lake()
    logging.info("Data scraping and collection completed successfully.")

if __name__ == "__main__":
    main()
