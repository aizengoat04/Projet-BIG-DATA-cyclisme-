import os
import sys
import json
import base64
import tempfile
from datetime import datetime

import requests
import rdata
import pandas as pd

# ==============================================================================
# SOURCE 1 : Étapes de cyclisme professionnel (données réelles)
# Dataset jenslemb/cyclingdata (issu de ProCyclingStats), récupéré via l'API REST
# GitHub. Contient pour chaque étape : date, ville de départ/arrivée, distance,
# dénivelé, profil, et surtout la VITESSE MOYENNE DU VAINQUEUR (km/h).
# ==============================================================================

GITHUB_API_URL = (
    "https://api.github.com/repos/jenslemb/cyclingdata/contents/data/cyclingdata.rda"
)
GITHUB_HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "Projet-BIG-DATA-cyclisme/2.0",
}

# Périmètre : les 3 Grands Tours, 2015-2024 (météo variée → bonne analyse)
RACES = {
    "Tour de France",
    "Giro d'Italia",
    "La Vuelta ciclista a España",
}
START_YEAR = 2015
END_YEAR = 2024


def fetch_rda_via_github_api():
    """Télécharge le fichier .rda via l'API REST GitHub (JSON -> base64 ou download_url)."""
    print(f"📡 Appel API REST GitHub : {GITHUB_API_URL}")
    resp = requests.get(GITHUB_API_URL, headers=GITHUB_HEADERS, timeout=40)
    resp.raise_for_status()
    meta = resp.json()

    content = meta.get("content")
    if content:  # petit fichier : contenu inclus en base64
        raw = base64.b64decode(content)
    else:        # gros fichier : GitHub renvoie un download_url
        dl = requests.get(meta["download_url"], headers=GITHUB_HEADERS, timeout=60)
        dl.raise_for_status()
        raw = dl.content

    print(f"   → {len(raw)} octets reçus.")
    return raw


def parse_and_filter(raw_bytes):
    """Parse le .rda en DataFrame, convertit la date R et filtre le périmètre."""
    with tempfile.NamedTemporaryFile(suffix=".rda", delete=False) as f:
        f.write(raw_bytes)
        tmp_path = f.name

    parsed = rdata.read_rda(tmp_path)
    df = list(parsed.values())[0]
    os.unlink(tmp_path)

    # La colonne 'date' est un Date R = nombre de jours depuis 1970-01-01
    df["date_real"] = pd.Timestamp("1970-01-01") + pd.to_timedelta(
        df["date"].astype("float"), unit="D"
    )

    df = df[df["race"].isin(RACES)]
    df = df[(df["year"] >= START_YEAR) & (df["year"] <= END_YEAR)]
    df = df.dropna(subset=["avg_speed_winner", "distance", "departure", "date_real"])

    print(f"   → {len(df)} étapes après filtrage ({START_YEAR}-{END_YEAR}, 3 Grands Tours).")
    return df


def to_records(df):
    records = []
    for _, row in df.iterrows():
        stage_id = (
            f"{row['race']}_{int(row['year'])}_{row['stage_num']}"
            .replace(" ", "-").replace("'", "")
        )
        records.append({
            "stage_id":         stage_id,
            "race":             str(row["race"]),
            "year":             int(row["year"]),
            "stage_num":        str(row["stage_num"]),
            "date":             row["date_real"].strftime("%Y-%m-%d"),
            "departure":        str(row["departure"]).strip(),
            "arrival":          (str(row["arrival"]).strip()
                                 if pd.notna(row["arrival"]) else None),
            "distance_km":      round(float(row["distance"]), 2),
            "vertical_meters":  (float(row["vertical_meters"])
                                 if pd.notna(row["vertical_meters"]) else None),
            "profile_score":    (float(row["profile_score"])
                                 if pd.notna(row["profile_score"]) else None),
            "avg_speed_winner": round(float(row["avg_speed_winner"]), 2),
            "won_how":          (str(row["won_how"])
                                 if pd.notna(row["won_how"]) else None),
        })
    return records


def extract_stages(group="cycling", entity="stages"):
    execution_date = datetime.now().strftime("%Y-%m-%d")
    target_dir = os.path.join("data", "raw", group, entity, execution_date)
    file_path = os.path.join(target_dir, "raw_stages.json")

    print(f"--- Ingestion Étapes Cyclisme Pro | Date : {execution_date} ---")
    os.makedirs(target_dir, exist_ok=True)

    raw = fetch_rda_via_github_api()
    df = parse_and_filter(raw)
    records = to_records(df)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    print(f"✅ SUCCÈS : {len(records)} étapes réelles → {file_path}")
    return True


if __name__ == "__main__":
    try:
        extract_stages()
    except Exception as err:
        print(f"❌ ERREUR : {err}")
        sys.exit(1)
