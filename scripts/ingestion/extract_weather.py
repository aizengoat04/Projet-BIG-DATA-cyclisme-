import os
import sys
import json
import time
from datetime import datetime

import requests

# ==============================================================================
# SOURCE 2 : Météo historique réelle (API REST Open-Meteo, sans clé)
#  - Géocodage  : ville de départ -> latitude/longitude
#  - Archive    : météo quotidienne (température, vent, précipitations) à la
#                 date exacte de chaque étape, sur le lieu de départ.
# Un cache disque évite de refaire les appels API à chaque exécution du DAG.
# ==============================================================================

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HEADERS = {"User-Agent": "Projet-BIG-DATA-cyclisme/2.0"}

CACHE_DIR = os.path.join("data", "cache")
GEO_CACHE = os.path.join(CACHE_DIR, "geocode.json")
WX_CACHE = os.path.join(CACHE_DIR, "weather.json")

# Indice de pays par course (la majorité des étapes y sont) pour lever les
# ambiguïtés de noms de villes (ex : "Valencia", "Cambridge").
RACE_COUNTRY = {
    "Tour de France": "FR",
    "Giro d'Italia": "IT",
    "La Vuelta ciclista a España": "ES",
}


def _load_cache(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_cache(path, data):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def _query_geocode(city, country_code=None):
    params = {"name": city, "count": 5, "language": "en"}
    r = requests.get(GEOCODE_URL, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    results = r.json().get("results") or []
    if country_code:  # on privilégie le pays attendu si présent
        for res in results:
            if res.get("country_code") == country_code:
                return res
    return results[0] if results else None


def geocode_city(city, country_code, cache):
    key = f"{city.lower().strip()}|{country_code or ''}"
    if key in cache:
        return cache[key]
    try:
        # 1) on cherche en privilégiant le pays de la course ;
        # 2) repli sans contrainte (étapes à l'étranger : Grand Départ, etc.)
        res = _query_geocode(city, country_code) or _query_geocode(city, None)
        coords = ({"lat": res["latitude"], "lon": res["longitude"]}
                  if res else None)
    except Exception as e:
        print(f"   ⚠️ géocodage échoué pour '{city}': {e}")
        coords = None
    cache[key] = coords
    time.sleep(0.15)  # politesse envers l'API
    return coords


def fetch_weather(lat, lon, date, cache):
    key = f"{lat:.3f},{lon:.3f},{date}"
    if key in cache:
        return cache[key]
    try:
        r = requests.get(ARCHIVE_URL, params={
            "latitude": lat, "longitude": lon,
            "start_date": date, "end_date": date,
            "daily": "temperature_2m_mean,temperature_2m_max,"
                     "wind_speed_10m_max,precipitation_sum",
            "timezone": "auto",
        }, headers=HEADERS, timeout=30)
        r.raise_for_status()
        d = (r.json().get("daily") or {})
        def first(name):
            v = d.get(name) or [None]
            return v[0] if v else None
        wx = {
            "temperature_c":     first("temperature_2m_mean"),
            "temperature_max_c": first("temperature_2m_max"),
            "wind_speed_kmh":    first("wind_speed_10m_max"),
            "precipitation_mm":  first("precipitation_sum"),
        }
    except Exception as e:
        print(f"   ⚠️ météo échouée ({key}): {e}")
        wx = None
    cache[key] = wx
    time.sleep(0.15)
    return wx


def extract_weather(group="cycling", entity="weather"):
    execution_date = datetime.now().strftime("%Y-%m-%d")

    stages_path = os.path.join("data", "raw", group, "stages",
                               execution_date, "raw_stages.json")
    target_dir = os.path.join("data", "raw", group, entity, execution_date)
    file_path = os.path.join(target_dir, "raw_weather.json")

    print(f"--- Ingestion Météo Open-Meteo | Date : {execution_date} ---")
    if not os.path.exists(stages_path):
        print(f"❌ Étapes introuvables : {stages_path} (lancer extract_stages d'abord)")
        sys.exit(1)
    os.makedirs(target_dir, exist_ok=True)

    with open(stages_path, encoding="utf-8") as f:
        stages = json.load(f)

    geo_cache = _load_cache(GEO_CACHE)
    wx_cache = _load_cache(WX_CACHE)

    records = []
    total = len(stages)
    for i, s in enumerate(stages, 1):
        country = RACE_COUNTRY.get(s.get("race"))
        coords = geocode_city(s["departure"], country, geo_cache)
        if not coords:
            continue
        wx = fetch_weather(coords["lat"], coords["lon"], s["date"], wx_cache)
        if not wx:
            continue
        # Filtre anti-aberrations (erreur de géocodage / valeur manquante)
        t = wx.get("temperature_c")
        if t is None or t < -40 or t > 55:
            continue
        records.append({
            "stage_id":  s["stage_id"],
            "date":      s["date"],
            "departure": s["departure"],
            "latitude":  coords["lat"],
            "longitude": coords["lon"],
            **wx,
        })
        if i % 50 == 0:
            print(f"   ... {i}/{total} étapes traitées")
            _save_cache(GEO_CACHE, geo_cache)
            _save_cache(WX_CACHE, wx_cache)

    _save_cache(GEO_CACHE, geo_cache)
    _save_cache(WX_CACHE, wx_cache)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    print(f"✅ SUCCÈS : météo pour {len(records)}/{total} étapes → {file_path}")
    return True


if __name__ == "__main__":
    try:
        extract_weather()
    except Exception as err:
        print(f"❌ ERREUR : {err}")
        sys.exit(1)
