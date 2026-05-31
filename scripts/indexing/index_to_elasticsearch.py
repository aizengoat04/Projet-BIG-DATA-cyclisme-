import os
import pandas as pd
from elasticsearch import Elasticsearch, helpers
from datetime import datetime
import sys

ELASTIC_HOST = os.environ.get("ELASTICSEARCH_HOST", "http://elasticsearch:9200")
INDEX_NAME = "cycling-performances"

def index_usage_to_elasticsearch(execution_date=None):
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    usage_data_path = f"data/usage/cycling/normalized_speed/{execution_date}"

    print(f"--- Indexation vers Elasticsearch | Date : {execution_date} ---")

    if not os.path.exists(usage_data_path):
        print(f"Erreur : Dossier introuvable {usage_data_path}")
        return

    try:
        es = Elasticsearch(ELASTIC_HOST)
        df = pd.read_parquet(usage_data_path)
        
        if "start_date_utc" in df.columns:
            df["start_date_utc"] = df["start_date_utc"].astype(str)

        documents = df.to_dict(orient="records")
        
        actions = [
            {
                "_index": INDEX_NAME,
                "_id": f"{doc["activity_id"]}_{execution_date}",
                "_source": doc
            }
            for doc in documents
        ]

        success, failed = helpers.bulk(es, actions)
        print(f"SUCCES : {success} documents indexes.")

    except Exception as e:
        print(f"ERREUR : {e}")
        raise

if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    index_usage_to_elasticsearch(args_date)
