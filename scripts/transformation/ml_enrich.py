import os
import sys
import glob
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error

# ==============================================================================
# MACHINE LEARNING — Analyse rigoureuse de l'impact météo sur la performance.
#
# Méthode :
#  1) Modèle BASELINE : vitesse ~ f(distance, dénivelé)        [parcours seul]
#  2) Modèle COMPLET  : vitesse ~ f(distance, dénivelé, météo) [+ météo]
#  Le gain de R² entre les deux quantifie ce que la MÉTÉO explique en plus.
#
#  On calcule aussi un RÉSIDU = vitesse réelle − vitesse attendue (baseline).
#  Ce résidu neutralise l'effet du type de parcours : la heatmap météo basée
#  sur le résidu montre alors l'effet PUR de la météo (à parcours équivalent).
#
#  R² évalué sur un jeu de TEST séparé (train/test split) -> métrique honnête.
# ==============================================================================

BASELINE_FEATURES = ["distance_km", "vertical_meters"]
WEATHER_FEATURES = ["temperature_c", "wind_speed_kmh", "precipitation_mm"]
FULL_FEATURES = BASELINE_FEATURES + WEATHER_FEATURES
TARGET = "avg_speed_winner"


def _fit_eval(df, features):
    """Entraîne une régression standardisée et renvoie (modèle, R²_test, MAE_test)."""
    X = df[features].values.astype(float)
    y = df[TARGET].values.astype(float)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)
    model = make_pipeline(StandardScaler(), LinearRegression())
    model.fit(X_tr, y_tr)
    pred_te = model.predict(X_te)
    return model, r2_score(y_te, pred_te), mean_absolute_error(y_te, pred_te)


def ml_enrich(execution_date=None):
    if not execution_date:
        execution_date = datetime.now().strftime("%Y-%m-%d")

    print(f"--- 🤖 ML Enrichissement | Date : {execution_date} ---")

    usage_base = os.path.join("data", "usage", "cycling", "normalized_speed")
    output_base = os.path.join("data", "usage", "cycling", "ml_enriched")

    all_dirs = sorted(d for d in glob.glob(os.path.join(usage_base, "*"))
                      if os.path.isdir(d))
    if not all_dirs:
        print("Aucune donnée historique — skip ML.")
        return

    dfs = []
    for d in all_dirs:
        try:
            dfs.append(pd.read_parquet(d))
        except Exception as e:
            print(f"Lecture impossible ({d}) : {e}")
    if not dfs:
        print("Impossible de lire les données — skip ML.")
        return

    df_history = pd.concat(dfs, ignore_index=True).drop_duplicates(subset="stage_id")
    df_clean = df_history[FULL_FEATURES + [TARGET]].dropna()

    if len(df_clean) < 40:
        print(f"Données insuffisantes ({len(df_clean)} lignes) — skip ML.")
        return

    # 1) Baseline (parcours seul) vs 2) Complet (+ météo)
    base_model, r2_base, mae_base = _fit_eval(df_clean, BASELINE_FEATURES)
    full_model, r2_full, mae_full = _fit_eval(df_clean, FULL_FEATURES)
    weather_gain = round(r2_full - r2_base, 4)

    print(f"Entraîné sur {len(df_clean)} étapes (R² sur jeu de test séparé) :")
    print(f"  • Baseline (distance+dénivelé)  : R²={r2_base:.3f}  MAE={mae_base:.2f} km/h")
    print(f"  • Complet  (+ météo)            : R²={r2_full:.3f}  MAE={mae_full:.2f} km/h")
    print(f"  ➜ Gain de R² apporté par la MÉTÉO : {weather_gain:+.3f}")

    # Coefficients météo du modèle complet (effet à parcours égal)
    lin = full_model.named_steps["linearregression"]
    print(f"  Coefficients (standardisés) : "
          f"{dict(zip(FULL_FEATURES, np.round(lin.coef_, 3)))}")

    # Enrichissement des données du jour
    today_path = os.path.join(usage_base, execution_date)
    if not os.path.exists(today_path):
        print(f"Données du jour introuvables : {today_path} — skip.")
        return

    df_today = pd.read_parquet(today_path)
    means = df_clean[FULL_FEATURES].mean()
    X_base = df_today[BASELINE_FEATURES].fillna(means).values.astype(float)
    X_full = df_today[FULL_FEATURES].fillna(means).values.astype(float)

    baseline_pred = base_model.predict(X_base)
    full_pred = full_model.predict(X_full)

    # RÉSIDU = vitesse réelle − vitesse attendue pour ce parcours
    df_today["speed_residual_kmh"] = np.round(
        df_today[TARGET].values - baseline_pred, 2)
    df_today["ml_predicted_speed_kmh"] = np.round(full_pred, 2)
    df_today["ml_delta_kmh"] = np.round(df_today[TARGET].values - full_pred, 2)
    df_today["r2_baseline"] = round(r2_base, 3)
    df_today["r2_full"] = round(r2_full, 3)
    df_today["weather_r2_gain"] = weather_gain

    out_dir = os.path.join(output_base, execution_date)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "ml_enriched.parquet")
    df_today.to_parquet(out_path, index=False)

    print(f"✅ ML enrichi → {out_path}")
    print(df_today[["stage_id", "avg_speed_winner",
                    "speed_residual_kmh", "ml_predicted_speed_kmh"]].head().to_string())


if __name__ == "__main__":
    args_date = sys.argv[1] if len(sys.argv) > 1 else None
    ml_enrich(args_date)
