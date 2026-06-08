import requests
import json
import time
import schedule
import logging
from datetime import datetime
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from models import SessionLocal
from models.disaster import Disaster, Tweet, DisasterType, PriorityLevel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

RELIEFWEB_URL = "https://api.reliefweb.int/v1/disasters"

DISASTER_TYPE_MAP = {
    "flood"          : DisasterType.FLOOD,
    "flash flood"    : DisasterType.FLOOD,
    "earthquake"     : DisasterType.EARTHQUAKE,
    "fire"           : DisasterType.FIRE,
    "wild fire"      : DisasterType.FIRE,
    "cyclone"        : DisasterType.CYCLONE,
    "hurricane"      : DisasterType.CYCLONE,
    "typhoon"        : DisasterType.CYCLONE,
    "storm"          : DisasterType.CYCLONE,
    "landslide"      : DisasterType.LANDSLIDE,
    "drought"        : DisasterType.DROUGHT,
}

HUMAN_NEEDS_MAP = {
    DisasterType.FLOOD      : ["rescue boats", "drinking water", "food", "temporary shelter", "medical aid"],
    DisasterType.EARTHQUAKE : ["search and rescue", "medical aid", "temporary shelter", "food", "water"],
    DisasterType.FIRE       : ["fire fighters", "evacuation", "medical aid", "temporary shelter"],
    DisasterType.CYCLONE    : ["evacuation", "temporary shelter", "food", "water", "medical aid"],
    DisasterType.LANDSLIDE  : ["search and rescue", "medical aid", "temporary shelter", "food"],
    DisasterType.DROUGHT    : ["drinking water", "food supplies", "agricultural support"],
    DisasterType.OTHER      : ["medical aid", "food", "water", "shelter"],
}

def map_disaster_type(type_name: str) -> DisasterType:
    type_lower = type_name.lower()
    for key, value in DISASTER_TYPE_MAP.items():
        if key in type_lower:
            return value
    return DisasterType.OTHER

def calculate_priority(disaster: dict) -> PriorityLevel:
    status = disaster.get("status", "").lower()
    if status == "alert":
        return PriorityLevel.HIGH
    elif status == "ongoing":
        return PriorityLevel.MEDIUM
    else:
        return PriorityLevel.LOW

def fetch_disasters(limit: int = 50) -> list:
    params = {
        "appname"              : "disaster-management-fyp",
        "limit"                : limit,
        "fields[include][]"    : ["name", "type", "country", "date", "status", "description"],
        "sort[]"               : "date:desc",
    }

    try:
        logger.info("Fetching disasters from ReliefWeb API...")
        response = requests.get(RELIEFWEB_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        disasters = data.get("data", [])
        logger.info(f"Fetched {len(disasters)} disasters")
        return disasters
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching from ReliefWeb: {e}")
        return []

def save_disasters(disasters: list):
    db = SessionLocal()
    saved  = 0
    skipped = 0

    try:
        for item in disasters:
            fields  = item.get("fields", {})
            name    = fields.get("name", "Unknown Disaster")

            existing = db.query(Disaster).filter(
                Disaster.title == name
            ).first()

            if existing:
                skipped += 1
                continue

            type_list    = fields.get("type", [{}])
            type_name    = type_list[0].get("name", "other") if type_list else "other"
            disaster_type = map_disaster_type(type_name)

            country_list = fields.get("country", [{}])
            country_name = country_list[0].get("name", "Unknown") if country_list else "Unknown"

            priority     = calculate_priority(fields)
            human_needs  = json.dumps(HUMAN_NEEDS_MAP.get(disaster_type, []))
            description  = fields.get("description", "")
            date_info    = fields.get("date", {})
            created_date = date_info.get("created", None)

            disaster = Disaster(
                title         = name,
                disaster_type = disaster_type,
                priority      = priority,
                location      = country_name,
                description   = description[:500] if description else "",
                source        = "reliefweb",
                human_needs   = human_needs,
            )

            db.add(disaster)
            saved += 1

        db.commit()
        logger.info(f"Saved: {saved} new disasters | Skipped: {skipped} duplicates")

    except Exception as e:
        db.rollback()
        logger.error(f"Database error: {e}")
    finally:
        db.close()

def run_collector():
    logger.info("Starting ReliefWeb collector...")
    disasters = fetch_disasters(limit=50)
    if disasters:
        save_disasters(disasters)

def start_scheduler():
    logger.info("Scheduler started — collecting every 30 minutes")
    run_collector()
    schedule.every(30).minutes.do(run_collector)
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    start_scheduler()