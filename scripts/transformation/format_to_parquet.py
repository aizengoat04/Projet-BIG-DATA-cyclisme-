import os
import sys
from datetime import datetime

# ==============================================================================
# CORRECTIFS WINDOWS (avant l'import de PySpark)
# ==============================================================================
os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp


def format_raw_to_parquet(execution_date=None):
    """RAW (JSON) -> FORMATTED (Parquet typé, dates UTC, colonnes normalisées)."""
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    spark = (SparkSession.builder
             .appName("CyclingDataLake-Formatting")
             .master("local[*]")
             .getOrCreate())

    print(f"--- 🚀 Formatage Spark | Date : {execution_date} ---")

    raw_stages_path = f"data/raw/cycling/stages/{execution_date}/raw_stages.json"
    raw_weather_path = f"data/raw/cycling/weather/{execution_date}/raw_weather.json"
    formatted_stages_dir = f"data/formatted/cycling/stages/{execution_date}"
    formatted_weather_dir = f"data/formatted/cycling/weather/{execution_date}"

    # ----- ÉTAPES -----
    if os.path.exists(raw_stages_path):
        print(f"📖 Lecture étapes : {raw_stages_path}")
        df = spark.read.json(raw_stages_path, multiLine=True)
        df_stages = df.select(
            col("stage_id").cast("string"),
            col("race").cast("string"),
            col("year").cast("integer"),
            col("stage_num").cast("string"),
            to_timestamp(col("date")).alias("start_date_utc"),
            col("departure").cast("string"),
            col("arrival").cast("string"),
            col("distance_km").cast("double"),
            col("vertical_meters").cast("double"),
            col("profile_score").cast("double"),
            col("avg_speed_winner").cast("double"),
            col("won_how").cast("string"),
        )
        df_stages.write.mode("overwrite").parquet(formatted_stages_dir)
        print(f"✅ Étapes -> Parquet : {formatted_stages_dir}")
    else:
        print(f"⚠️ Étapes introuvables : {raw_stages_path}")

    # ----- MÉTÉO -----
    if os.path.exists(raw_weather_path):
        print(f"📖 Lecture météo : {raw_weather_path}")
        df = spark.read.json(raw_weather_path, multiLine=True)
        df_weather = df.select(
            col("stage_id").cast("string"),
            col("departure").cast("string").alias("weather_city"),
            col("latitude").cast("double"),
            col("longitude").cast("double"),
            col("temperature_c").cast("double"),
            col("temperature_max_c").cast("double"),
            col("wind_speed_kmh").cast("double"),
            col("precipitation_mm").cast("double"),
        )
        df_weather.write.mode("overwrite").parquet(formatted_weather_dir)
        print(f"✅ Météo -> Parquet : {formatted_weather_dir}")
    else:
        print(f"⚠️ Météo introuvable : {raw_weather_path}")

    spark.stop()


if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    format_raw_to_parquet(args_date)
