import os
import sys
from datetime import datetime

# ==============================================================================
# CORRECTIFS SPÉCIFIQUES POUR WINDOWS
# ==============================================================================
os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, round

def combine_and_calculate_kpis(execution_date=None):
    """
    Charge les fichiers Parquet de la couche 'formatted', opère la jointurez
    et applique la formule de traînée aérodynamique pour créer la couche 'usage'.
    """
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    spark = SparkSession.builder \
        .appName("CyclingDataLake-Combination") \
        .master("local[*]") \
        .getOrCreate()

    print(f"--- 🚴 Début de la Combinaison & Calcul Aérodynamique | Date : {execution_date} ---")

    # Chemins des données d'entrée (Formatted) et de sortie (Usage)
    formatted_activities_path = f"data/formatted/cycling/activities/{execution_date}"
    formatted_weather_path = f"data/formatted/cycling/weather/{execution_date}"
    usage_output_dir = f"data/usage/cycling/normalized_speed/{execution_date}"

    if os.path.exists(formatted_activities_path) and os.path.exists(formatted_weather_path):
        # 1. Chargement des tables Parquet
        df_activities = spark.read.parquet(formatted_activities_path)
        df_weather = spark.read.parquet(formatted_weather_path)

        print("📊 Croisement des données (Jointure des flux)...")
        # On fait une jointure (CrossJoin car la météo est unique pour la journée/ville)
        df_combined = df_activities.crossJoin(df_weather)

        # 2. Constantes physiques pour le calcul de l'aérodynamisme
        R_SPECIFIC = 287.05   # Constante spécifique du gaz pour l'air sec J/(kg·K)
        CD_A = 0.32          # Coefficient de traînée (Cd) x Surface frontale (A) moyen pour un cycliste

        print("🧬 Application du modèle physique (Calcul de la Puissance Pure)...")
        # Étape A : Convertir la température en Kelvin (T_K = T_C + 273.15)
        # Étape B : Convertir la pression en Pascals (P_Pa = P_hPa * 100)
        # Étape C : Calculer la densité de l'air (Rho = P_Pa / (R * T_K))
        
        # Étape D : Estimation du vent relatif (Modèle simplifié)
        # On considère que si le vent souffle dans la direction du cycliste (différence d'angle faible), 
        # il aide. Sinon, il freine. 
        # Note : Sans la trace GPS précise (polyline), on simule l'impact moyen du vent.
        
        df_with_kpis = df_combined \
            .withColumn("temp_kelvin", col("temperature_celsius") + lit(273.15)) \
            .withColumn("pressure_pascal", col("atmospheric_pressure_hpa") * lit(100)) \
            .withColumn("air_density_rho", col("pressure_pascal") / (lit(R_SPECIFIC) * col("temp_kelvin"))) \
            .withColumn("aero_power_loss_watts", 
                        lit(0.5) * col("air_density_rho") * (col("average_speed") ** 3) * lit(CD_A)) \
            .withColumn("pure_power_score", 
                        (col("aero_power_loss_watts") * (lit(1) + (col("wind_speed_m_s") / col("average_speed")))))

        # Étape E : Calcul d'un "Index d'effort corrigé"
        df_final = df_with_kpis.withColumn(
            "wind_exposure_index", 
            round((col("wind_speed_m_s") / col("average_speed")) * lit(100), 2)
        ).withColumn(
            "aero_power_loss_watts", round(col("aero_power_loss_watts"), 2)
        ).withColumn(
            "pure_power_score", round(col("pure_power_score"), 2)
        ).withColumn(
            "air_density_rho", round(col("air_density_rho"), 4)
        )

        # 3. Sélection des colonnes finales pour l'exposition (Kibana)
        df_exposed = df_final.select(
            "activity_id", "activity_name", "activity_type", "distance", 
            "moving_time", "average_speed", "start_date_utc",
            "city_name", "temperature_celsius", "wind_speed_m_s", "wind_degree",
            "air_density_rho", "aero_power_loss_watts", "pure_power_score", "wind_exposure_index"
        )

        # 4. Stockage permanent dans la couche USAGE au format Parquet
        df_exposed.write.mode("overwrite").parquet(usage_output_dir)
        print(f"✅ ÉTAPE RÉUSSIE : Données enrichies enregistrées dans : {usage_output_dir}")
        df_exposed.show(5, truncate=False) # Affiche un aperçu du résultat dans le terminal

    else:
        print("❌ Erreur : Fichiers Parquet manquants dans la couche 'formatted'.")

    spark.stop()

if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    combine_and_calculate_kpis(args_date)