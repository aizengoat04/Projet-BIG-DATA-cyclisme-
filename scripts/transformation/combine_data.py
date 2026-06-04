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
from pyspark.sql.functions import col, round as sround, when


def combine_and_calculate_kpis(execution_date=None):
    """
    Jointure ÉTAPES ⋈ MÉTÉO (sur stage_id) -> couche USAGE.
    Crée la valeur : croiser performance réelle (vitesse du vainqueur) avec la
    météo réelle du jour pour mesurer l'impact météo -> performance.
    """
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    spark = (SparkSession.builder
             .appName("CyclingDataLake-Combination")
             .master("local[*]")
             .getOrCreate())

    print(f"--- 🚴 Combinaison Étapes + Météo | Date : {execution_date} ---")

    stages_path = f"data/formatted/cycling/stages/{execution_date}"
    weather_path = f"data/formatted/cycling/weather/{execution_date}"
    usage_output_dir = f"data/usage/cycling/normalized_speed/{execution_date}"

    if not (os.path.exists(stages_path) and os.path.exists(weather_path)):
        print("❌ Fichiers Parquet 'formatted' manquants.")
        spark.stop()
        return

    df_stages = spark.read.parquet(stages_path)
    df_weather = spark.read.parquet(weather_path)

    print("📊 Jointure des deux sources sur stage_id...")
    df = df_stages.join(
        df_weather.drop("weather_city"), on="stage_id", how="inner"
    )

    # KPI dérivés
    df = (df
          # ratio de grimpe (m de dénivelé par km) : difficulté du parcours
          .withColumn("climb_ratio_m_per_km",
                      sround(col("vertical_meters") / col("distance_km"), 1))
          # drapeau pluie (précipitations > 1 mm)
          .withColumn("is_rainy", when(col("precipitation_mm") > 1.0, 1).otherwise(0))
          )

    df_exposed = df.select(
        "stage_id", "race", "year", "stage_num", "start_date_utc",
        "departure", "arrival",
        "distance_km", "vertical_meters", "profile_score", "climb_ratio_m_per_km",
        "avg_speed_winner", "won_how",
        "latitude", "longitude",
        "temperature_c", "temperature_max_c", "wind_speed_kmh",
        "precipitation_mm", "is_rainy",
    )

    df_exposed.write.mode("overwrite").parquet(usage_output_dir)
    print(f"✅ Usage enregistré : {usage_output_dir}  ({df_exposed.count()} étapes)")
    df_exposed.show(5, truncate=False)

    spark.stop()


if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    combine_and_calculate_kpis(args_date)
