import os
import sys
from datetime import datetime

# ==============================================================================
# CORRECTIFS SPÉCIFIQUES POUR WINDOWS (À placer AVANT l'import de PySpark)
# ==============================================================================
# 1. Force Spark à utiliser l'IP locale au lieu du nom de PC avec un underscore (PC_DAOUD)
os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

# 2. Indique explicitement à Spark quel exécutable Python utiliser
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp, from_unixtime

def format_raw_to_parquet(execution_date=None):
    """
    Lit les fichiers JSON bruts des activités et de la météo,
    applique un typage strict, normalise les dates en UTC,
    et écrit le résultat au format compressé Parquet.
    """
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    # Initialisation de la session Spark locale
    spark = SparkSession.builder \
        .appName("CyclingDataLake-Formatting") \
        .master("local[*]") \
        .getOrCreate()

    print(f"--- 🚀 Lancement du Formatage Spark | Date cible : {execution_date} ---")

    # Définition des chemins d'accès (Entrée RAW -> Sortie FORMATTED)
    raw_activities_path = f"data/raw/cycling/activities/{execution_date}/raw_activities.json"
    raw_weather_path = f"data/raw/cycling/weather/{execution_date}/raw_weather.json"

    formatted_activities_dir = f"data/formatted/cycling/activities/{execution_date}"
    formatted_weather_dir = f"data/formatted/cycling/weather/{execution_date}"

    # ==========================================================================
    # 1. TRAITEMENT DES ACTIVITÉS STRAVA
    # ==========================================================================
    if os.path.exists(raw_activities_path):
        print(f"📖 Lecture des activités brutes : {raw_activities_path}")
        df_activities = spark.read.json(raw_activities_path, multiLine=True)
        
        df_activities_cleaned = df_activities.select(
            col("id").cast("long").alias("activity_id"),
            col("athlete.id").cast("long").alias("athlete_id"),
            col("name").cast("string").alias("activity_name"),
            col("distance").cast("double"),
            col("moving_time").cast("integer"),
            col("elapsed_time").cast("integer"),
            col("total_elevation_gain").cast("double"),
            col("type").cast("string").alias("activity_type"),
            to_timestamp(col("start_date")).alias("start_date_utc"),
            col("average_speed").cast("double"),
            col("max_speed").cast("double"),
            col("start_latlng")[0].cast("double").alias("start_lat"),
            col("start_latlng")[1].cast("double").alias("start_lng")
        )
        
        df_activities_cleaned.write.mode("overwrite").parquet(formatted_activities_dir)
        print(f"✅ Activités converties en Parquet : {formatted_activities_dir}")
    else:
        print(f"⚠️ Fichier d'activités introuvable pour le : {execution_date}")

    # ==========================================================================
    # 2. TRAITEMENT DE LA MÉTÉO OPENWEATHERMAP
    # ==========================================================================
    if os.path.exists(raw_weather_path):
        print(f"📖 Lecture de la météo brute : {raw_weather_path}")
        df_weather = spark.read.json(raw_weather_path, multiLine=True)
        
        df_weather_cleaned = df_weather.select(
            col("id").cast("long").alias("city_id"),
            col("name").cast("string").alias("city_name"),
            to_timestamp(from_unixtime(col("dt"))).alias("weather_date_utc"),
            col("main.temp").cast("double").alias("temperature_celsius"),
            col("main.pressure").cast("integer").alias("atmospheric_pressure_hpa"),
            col("main.humidity").cast("integer").alias("humidity_percentage"),
            col("wind.speed").cast("double").alias("wind_speed_m_s"),
            col("wind.deg").cast("integer").alias("wind_degree"),
            col("coord.lat").cast("double").alias("city_lat"),
            col("coord.lon").cast("double").alias("city_lng")
        )
        
        df_weather_cleaned.write.mode("overwrite").parquet(formatted_weather_dir)
        print(f"✅ Météo convertie en Parquet : {formatted_weather_dir}")
    else:
        print(f"⚠️ Fichier météo introuvable pour le : {execution_date}")

    spark.stop()

if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    format_raw_to_parquet(args_date)