import os
import json
import requests
from datetime import datetime
import sys

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# Note : Pour Airflow, il est préférable d'utiliser les Variables Airflow 
# ou des Variables d'Environnement pour sécuriser la clé API.
API_KEY = os.environ.get("OPENWEATHER_API_KEY", "0d835c53052589681265197362a1657f")
CITY = "Paris"  # Ville de référence (peut être passée en argument du script)
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

def extract_weather(group="cycling", entity="weather"):
    """
    Extrait les données météo (vent, direction, température) via OpenWeatherMap.
    Sauvegarde le flux JSON brut dans la couche 'raw' du Data Lake.
    
    Structure cible : data/raw/cycling/weather/YYYY-MM-DD/raw_weather.json
    """
    
    # 1. Gestion du partitionnement temporel (Date du jour)
    execution_date = datetime.now().strftime("%Y-%m-%d")
    
    # Construction du chemin dynamique conforme aux contraintes du projet
    target_dir = os.path.join("data", "raw", group, entity, execution_date)
    file_name = "raw_weather.json"
    file_path = os.path.join(target_dir, file_name)
    
    print(f"--- Ingestion Météo : {CITY} | Date : {execution_date} ---")
    
    # Création récursive des répertoires (si manquants)
    os.makedirs(target_dir, exist_ok=True)
    
    # 2. Paramètres de l'API
    # units='metric' : vent en m/s et température en Celsius
    params = {
        "q": CITY,
        "appid": API_KEY,
        "units": "metric",
        "lang": "fr"
    }
    
    try:
        # 3. Appel à l'API avec timeout (best practice pour les workers Airflow)
        response = requests.get(BASE_URL, params=params, timeout=20)
        
        # Vérification du succès de la requête
        response.raise_for_status()
        
        # Extraction du contenu JSON
        raw_data = response.json()
        
        # 4. Sauvegarde dans le Data Lake (Format RAW immuable)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(raw_data, f, indent=4, ensure_ascii=False)
            
        print(f"SUCCÈS : Données brutes persistées dans {file_path}")
        return True

    except requests.exceptions.HTTPError as http_err:
        print(f"ERREUR API (HTTP) : {http_err}")
        raise
    except requests.exceptions.RequestException as req_err:
        print(f"ERREUR RÉSEAU : {req_err}")
        raise
    except Exception as err:
        print(f"ERREUR INATTENDUE : {err}")
        raise

if __name__ == "__main__":
    try:
        extract_weather()
    except Exception:
        sys.exit(1)
