# 🚴 Big Data — Impact de la météo sur la performance en cyclisme pro

Pipeline **end-to-end** (Datalake) qui croise les résultats réels des **Grands Tours**
(Tour de France, Giro, Vuelta) avec la **météo historique** de chaque étape, pour
mesurer l'effet de la météo sur la vitesse des coureurs. Orchestré par **Airflow**,
transformé avec **Spark**, enrichi par **Machine Learning**, exposé dans **Kibana**.

---

## 🧱 Architecture

```
                ┌── API REST GitHub ──► étapes pro (date, ville, distance, vitesse)
   Ingestion ───┤
   (Python)     ├── API REST Open-Meteo (archive) ──► météo de chaque étape
                └── API REST Open-Meteo (forecast) ──► météo LIVE (refresh quotidien)
                       │
   Formatting (Spark) ─┴─► Parquet typé, dates UTC          data/formatted/
   Combination (Spark) ──► jointure étape ⋈ météo           data/usage/
   Machine Learning ─────► modèle baseline vs +météo + résidu
   Indexing ─────────────► Elasticsearch
   Dashboarding ─────────► Kibana (heatmap, effet pluie, météo du jour)
```

### Les 2 sources de données (toutes deux via API REST, sans clé)
| Source | API | Rafraîchissement |
|---|---|---|
| Étapes de cyclisme pro | API REST **GitHub** (dataset `jenslemb/cyclingdata`, issu de ProCyclingStats) | historique |
| Météo (archive + live) | API REST **Open-Meteo** (archive historique + forecast) | **quotidien** (météo live) |

### Datalake — convention de nommage
```
data/
├── raw/        cycling/{stages,weather,live_weather}/<date>/   (JSON brut)
├── formatted/  cycling/{stages,weather}/<date>/                (Parquet typé, UTC)
├── usage/      cycling/{normalized_speed,ml_enriched}/<date>/  (jointure + ML)
└── cache/      geocode.json, weather.json                      (cache des appels API)
```

---

## 🚀 Lancement (1 seule commande)

**Prérequis :** Docker Desktop (avec Docker Compose).

```bash
git clone https://github.com/aizengoat04/Projet-BIG-DATA-cyclisme-.git
cd Projet-BIG-DATA-cyclisme-

cp .env.example .env          # (Linux/Mac : echo "AIRFLOW_UID=$(id -u)" >> .env)

docker compose build          # construit l'image Airflow (Spark, ML, rdata...)
docker compose up -d          # démarre Airflow + Elasticsearch + Kibana
```

Puis :
1. **Airflow** → http://localhost:8080 (login `airflow` / `airflow`)
2. Activer et lancer le DAG **`big_data_cycling_pipeline`** (bouton ▶).
   La 1ʳᵉ exécution prend ~5-7 min (≈630 appels météo, mis en cache ensuite).
3. **Kibana** → http://localhost:5601 → *Dashboard* →
   **« Cyclisme Pro — Impact de la Météo sur la Performance »**

> Tout le pipeline (ingestion → transformation → ML → indexation → dashboard)
> se lance **en une fois** via ce DAG unique. Le dashboard est créé automatiquement.

---

## 📊 Le DAG (`big_data_cycling_pipeline`)

```
ingest_cycling_stages → ingest_weather_data → format_to_parquet
   → combine_stages_weather → ml_enrich → index_to_elasticsearch ┐
ingest_live_weather ──────────────────────────────────────────────┴→ setup_kibana_dashboard
```

| Tâche | Rôle |
|---|---|
| `ingest_cycling_stages` | Étapes pro via API GitHub |
| `ingest_weather_data` | Météo historique par étape (Open-Meteo) |
| `ingest_live_weather` | Météo live des villes des Grands Tours (refresh quotidien) |
| `format_to_parquet` | RAW → Parquet typé (Spark), dates UTC |
| `combine_stages_weather` | Jointure étape ⋈ météo (Spark) |
| `ml_enrich` | Régression : baseline vs +météo, calcul du résidu |
| `index_to_elasticsearch` | Indexation dans Elastic |
| `setup_kibana_dashboard` | Création auto du data view + dashboard |

---

## 🔬 Résultat & méthode

On isole l'effet **pur** de la météo grâce à un **résidu de vitesse** :
`résidu = vitesse réelle − vitesse attendue (modèle distance + dénivelé)`.

Deux modèles comparés (R² sur jeu de test séparé) :
- **Baseline** (distance + dénivelé) vs **Complet** (+ météo) → le gain de R² quantifie l'apport de la météo.

**Conclusion** : le terrain (dénivelé) domine la vitesse ; la météo a un effet faible
mais réel, le plus net étant la **pluie** (~0,65 km/h de moins à parcours équivalent).

---

## 🗂️ Structure du dépôt
```
.
├── docker-compose.yaml     # Airflow + Elasticsearch + Kibana
├── Dockerfile              # image Airflow (pyspark, scikit-learn, rdata...)
├── .env.example            # config (aucune clé API requise)
├── dags/
│   └── cycling_pipeline.py # le DAG
├── scripts/
│   ├── ingestion/          # extract_stages, extract_weather, extract_live_weather
│   ├── transformation/     # format_to_parquet, combine_data, ml_enrich
│   └── indexing/           # index_to_elasticsearch, setup_kibana
└── docs/                   # sujet + rapport
```

## 🛠️ Stack
Apache Airflow · Apache Spark (PySpark) · scikit-learn · Elasticsearch · Kibana · Docker
