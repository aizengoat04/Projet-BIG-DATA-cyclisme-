import os
import json
import requests
from datetime import datetime
import sys

# ==============================================================================
# CONFIGURATION ENVIROMENT
# ==============================================================================
CLIENT_ID = os.environ.get("STRAVA_CLIENT_ID", "247776")
CLIENT_SECRET = os.environ.get("STRAVA_CLIENT_SECRET", "a9356e48a2255a95b10b67376707776f12b2e961")
REFRESH_TOKEN = os.environ.get("STRAVA_REFRESH_TOKEN", "7bfa3aa776a1d89f22aa156858c9f8eb69308342")


def _require_strava_credentials():
    missing = [
        name
        for name, value in [
            ("STRAVA_CLIENT_ID", CLIENT_ID),
            ("STRAVA_CLIENT_SECRET", CLIENT_SECRET),
            ("STRAVA_REFRESH_TOKEN", REFRESH_TOKEN),
        ]
        if not value or value.startswith("VOTRE_")
    ]

    if missing:
        raise RuntimeError(
            "Missing required Strava environment variables or placeholders remaining: " + ", ".join(missing)
        )

def get_fresh_access_token():
    """
    Utilise le refresh token pour obtenir un access token valide.
    Obligatoire pour les lancements automatisés (Airflow Workers).
    """
    _require_strava_credentials()

    auth_url = "https://www.strava.com/oauth/token"
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
        "grant_type": "refresh_token"
    }
    
    print("🔄 Renouvellement du token d'accès Strava...")
    res = requests.post(auth_url, data=payload, timeout=10)

    try:
        res.raise_for_status()
    except requests.exceptions.HTTPError as http_err:
        response_body = res.text.strip()
        message = f"{http_err}. Response body: {response_body or '<empty>'}"
        raise requests.exceptions.HTTPError(message, response=res) from http_err

    return res.json()["access_token"]

def extract_activities(group="cycling", entity="activities"):
    """
    Extrait les vraies activités de l'athlète via l'API Strava.
    Sauvegarde le flux JSON brut dans la couche 'raw' du Data Lake.
    """
    execution_date = datetime.now().strftime("%Y-%m-%d")
    target_dir = os.path.join("data", "raw", group, entity, execution_date)
    file_name = "raw_activities.json"
    file_path = os.path.join(target_dir, file_name)
    
    print(f"--- Ingestion API Strava | Date : {execution_date} ---")
    os.makedirs(target_dir, exist_ok=True)
    
    try:
        # 1. Récupération d'un token valide
        access_token = get_fresh_access_token()
        
        # 2. Appel de l'API Strava pour récupérer les dernières activités
        activities_url = "https://www.strava.com/api/v3/athlete/activities"
        headers = {"Authorization": f"Bearer {access_token}"}
        
        # On récupère les 10 dernières activités
        params = {"per_page": 10, "page": 1}
        
        response = requests.get(activities_url, headers=headers, params=params, timeout=20)
        response.raise_for_status()
        
        raw_data = response.json()
        
        # 3. Persistance dans la couche brute (RAW)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(raw_data, f, indent=4, ensure_ascii=False)
            
        print(f"✅ SUCCÈS : {len(raw_data)} activités Strava enregistrées dans {file_path}")
        return True

    except requests.exceptions.HTTPError as http_err:
        print(f"❌ ERREUR API STRAVA (HTTP) : {http_err}")
        raise
    except Exception as err:
        print(f"❌ ERREUR INATTENDUE : {err}")
        raise

if __name__ == "__main__":
    try:
        extract_activities()
    except Exception:
        sys.exit(1)