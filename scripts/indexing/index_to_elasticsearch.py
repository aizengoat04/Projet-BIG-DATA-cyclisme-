import os
import sys
import math
import pandas as pd
from elasticsearch import Elasticsearch, helpers
from datetime import datetime

ELASTIC_HOST = os.environ.get("ELASTICSEARCH_HOST", "http://elasticsearch:9200")
INDEX_NAME = "cycling-performances"

# Mapping explicite : start_date_utc en vrai 'date' (sinon Kibana le devine en
# 'text' et le filtre temporel ne renvoie rien), villes/course en 'keyword'.
INDEX_MAPPING = {
    "mappings": {
        "properties": {
            "start_date_utc": {
                "type": "date",
                "format": "yyyy-MM-dd HH:mm:ss||yyyy-MM-dd'T'HH:mm:ss||"
                          "yyyy-MM-dd||epoch_millis",
            },
            "stage_id":  {"type": "keyword"},
            "race":      {"type": "keyword"},
            "departure": {"type": "keyword"},
            "arrival":   {"type": "keyword"},
            "won_how":   {"type": "keyword"},
            "stage_num": {"type": "keyword"},
            "year":      {"type": "integer"},
        }
    }
}


def ensure_index(es):
    if not es.indices.exists(index=INDEX_NAME):
        es.indices.create(index=INDEX_NAME, body=INDEX_MAPPING)
        print(f"Index '{INDEX_NAME}' créé avec mapping explicite.")


def index_to_elasticsearch(execution_date=None):
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    ml_path = os.path.join("data", "usage", "cycling", "ml_enriched",
                           execution_date, "ml_enriched.parquet")
    fallback = os.path.join("data", "usage", "cycling", "normalized_speed",
                            execution_date)

    if os.path.exists(ml_path):
        data_path = ml_path
        print(f"--- Indexation ML-enrichie | {execution_date} ---")
    elif os.path.exists(fallback):
        data_path = fallback
        print(f"--- Indexation standard | {execution_date} ---")
    else:
        print(f"ERREUR : aucune donnée pour {execution_date}")
        return

    es = Elasticsearch(ELASTIC_HOST)
    ensure_index(es)

    df = pd.read_parquet(data_path)
    if "start_date_utc" in df.columns:
        df["start_date_utc"] = df["start_date_utc"].astype(str)

    def clean(doc):
        # Elasticsearch refuse les NaN/Infini : on les remplace par None (null JSON)
        return {k: (None if isinstance(v, float) and not math.isfinite(v) else v)
                for k, v in doc.items()}

    actions = [
        {"_index": INDEX_NAME, "_id": doc["stage_id"], "_source": clean(doc)}
        for doc in df.to_dict(orient="records")
    ]

    success, failed = helpers.bulk(es, actions)
    print(f"SUCCÈS : {success} étapes indexées dans '{INDEX_NAME}'.")
    if failed:
        print(f"ÉCHECS : {len(failed)} documents non indexés.")


if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    index_to_elasticsearch(args_date)
