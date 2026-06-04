import os
import sys
import json
from datetime import datetime

import requests
from elasticsearch import Elasticsearch

# ==============================================================================
# SOURCE À RAFRAÎCHISSEMENT QUOTIDIEN (consigne du sujet)
# Météo LIVE (Open-Meteo forecast, API REST sans clé) pour les villes
# emblématiques des 3 Grands Tours. Ces données changent à chaque exécution du
# DAG (toutes les 15 min) -> le dashboard devient "intéressant à suivre".
# ==============================================================================

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HEADERS = {"User-Agent": "Projet-BIG-DATA-cyclisme/2.0"}

ELASTIC_HOST = os.environ.get("ELASTICSEARCH_HOST", "http://elasticsearch:9200")
LIVE_INDEX = "cycling-live-weather"

# Villes-clés des Grands Tours (coordonnées en dur => robuste, sans géocodage)
CITIES = [
    {"city": "Paris (Tour de France)",   "lat": 48.8566, "lon": 2.3522},
    {"city": "Madrid (La Vuelta)",       "lat": 40.4168, "lon": -3.7038},
    {"city": "Roma (Giro d'Italia)",     "lat": 41.9028, "lon": 12.4964},
    {"city": "Milano (Giro d'Italia)",   "lat": 45.4642, "lon": 9.1900},
    {"city": "Bilbao (Grand Départ '23)", "lat": 43.2630, "lon": -2.9350},
    {"city": "Nice (Tour de France)",    "lat": 43.7102, "lon": 7.2620},
]

LIVE_MAPPING = {
    "mappings": {
        "properties": {
            "observed_at":      {"type": "date",
                                 "format": "yyyy-MM-dd HH:mm:ss"},
            "city":             {"type": "keyword"},
            "temperature_c":    {"type": "float"},
            "wind_speed_kmh":   {"type": "float"},
            "precipitation_mm": {"type": "float"},
        }
    }
}


def fetch_current(lat, lon):
    r = requests.get(FORECAST_URL, params={
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,wind_speed_10m,precipitation",
        "timezone": "auto",
    }, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json().get("current", {})


def extract_live_weather(group="cycling", entity="live_weather"):
    execution_date = datetime.now().strftime("%Y-%m-%d")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    target_dir = os.path.join("data", "raw", group, entity, execution_date)
    os.makedirs(target_dir, exist_ok=True)
    file_path = os.path.join(target_dir, "raw_live_weather.json")

    print(f"--- Ingestion Météo LIVE | {now_str} ---")

    records = []
    for c in CITIES:
        try:
            cur = fetch_current(c["lat"], c["lon"])
            records.append({
                "observed_at":      now_str,
                "city":             c["city"],
                "temperature_c":    cur.get("temperature_2m"),
                "wind_speed_kmh":   cur.get("wind_speed_10m"),
                "precipitation_mm": cur.get("precipitation"),
            })
            print(f"  {c['city']:<28} {cur.get('temperature_2m')}°C, "
                  f"vent {cur.get('wind_speed_10m')} km/h")
        except Exception as e:
            print(f"  ⚠️ {c['city']} : {e}")

    # Couche RAW
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    # Indexation directe (flux léger temps réel) : 1 doc par ville, mis à jour
    es = Elasticsearch(ELASTIC_HOST)
    if not es.indices.exists(index=LIVE_INDEX):
        es.indices.create(index=LIVE_INDEX, body=LIVE_MAPPING)
        print(f"Index '{LIVE_INDEX}' créé.")
    for doc in records:
        es.index(index=LIVE_INDEX, id=doc["city"], document=doc)

    print(f"✅ SUCCÈS : {len(records)} villes → {file_path} + index '{LIVE_INDEX}'")
    return True


if __name__ == "__main__":
    try:
        extract_live_weather()
    except Exception as err:
        print(f"❌ ERREUR : {err}")
        sys.exit(1)
