# Rapport & démo — Big Data Cyclisme × Météo

Document de travail : **plan du rapport PDF** (max 10 pages) + **script de la vidéo** (max 10 min).

---

## 📄 Plan du rapport PDF (10 pages max)

### Page 1 — Page de garde
- Titre : *Impact de la météo sur la performance en cyclisme professionnel*
- Noms, formation, date. Capture du dashboard Kibana en illustration.

### Page 2 — Introduction & problématique (½ page) + Thème (½ page)
- **Problématique** : la météo influence-t-elle la vitesse des coureurs des Grands Tours ?
- **Thème** : sport / cyclisme. Pourquoi : passion + données publiques riches.
- **Valeur attendue** : quantifier l'effet météo *à parcours équivalent*.

### Page 3 — Sources de données (les 2 API REST)
- **Source 1** — Étapes pro : dataset `jenslemb/cyclingdata` (issu de ProCyclingStats),
  récupéré via l'**API REST GitHub**. Champs : date, ville, distance, dénivelé,
  profil, **vitesse du vainqueur**. Périmètre : 3 Grands Tours, 2015-2024 (~630 étapes).
- **Source 2** — Météo : **API REST Open-Meteo** (archive historique par étape +
  géocodage ville→coordonnées) et **forecast** (météo live, rafraîchie quotidiennement).
- Justifier : pourquoi pas Strava (OAuth par utilisateur, ToS) ni ProCyclingStats
  direct (Cloudflare). → choix d'un dataset figé fiable + API publique sans clé.

### Page 4 — Architecture Datalake & orchestration
- Schéma : Ingestion → Formatted → Usage → Index → Dashboard.
- Convention de nommage `data/<layer>/<group>/<dataEntity>/<dateVersion>/`.
- 1 seul **DAG Airflow** (`big_data_cycling_pipeline`), graphe des 8 tâches.
- Capture du graphe Airflow (tâches vertes).

### Page 5 — Ingestion (couche RAW)
- Extraction via API REST (extraits de code `extract_stages.py`, `extract_weather.py`).
- Gestion du cache (géocodage + météo) pour la performance et le respect des API.
- Source à refresh quotidien (`extract_live_weather.py`).

### Page 6 — Formatting & Combination (Spark)
- Typage strict, **dates en UTC**, normalisation des colonnes → **Parquet**.
- Jointure des 2 sources sur `stage_id` (Spark) → couche `usage`.
- KPI dérivés (climb_ratio, is_rainy).

### Page 7 — Machine Learning (analyse rigoureuse)
- 2 régressions : **baseline** (distance+dénivelé) vs **complète** (+météo),
  R² évalué sur **jeu de test séparé** (train/test split).
- **Résidu de vitesse** = réelle − attendue → neutralise le type d'étape.
- Tableau des coefficients standardisés (effet isolé de chaque variable).

### Page 8 — Résultats & dashboard Kibana
- Captures : heatmap (résidu = Température×Vent), **effet pluie**, météo du jour.
- **Conclusion chiffrée** :
  - Le **dénivelé domine** la vitesse (coef. de loin le plus fort).
  - La météo ajoute peu au pouvoir prédictif (gain R² ≈ 0).
  - Mais la **pluie** a un effet réel : **~0,65 km/h** de moins à parcours équivalent
    (sec ≈ +0,12 km/h de résidu, pluie ≈ −0,53 km/h).
  - Limite honnête : on a la *vitesse* du vent, pas sa *direction* (face/dos).

### Page 9 — Choix techniques & difficultés
- Pourquoi Spark, ML, cache, mapping Elasticsearch explicite (date vs text).
- Difficultés rencontrées & solutions (Cloudflare PCS, géocodage ambigu, NaN ES…).

### Page 10 — Bilan vs barème & perspectives
- Cases obligatoires validées + bonus (clean naming, refresh quotidien, ML).
- Pistes : S3/LocalStack, Kafka temps réel, direction du vent, déploiement cloud.

---

## 🎥 Script vidéo (≤ 10 min)

| Temps | Contenu à montrer |
|---|---|
| 0:00-1:00 | **Intro & problématique** : « la météo ralentit-elle les coureurs ? » Thème + les 2 sources API REST. |
| 1:00-2:30 | **Architecture** : schéma Datalake + dossier `data/` (raw/formatted/usage). Montrer la convention de nommage. |
| 2:30-4:30 | **Airflow** (localhost:8080) : ouvrir le DAG, montrer le graphe des 8 tâches, **le lancer**, expliquer chaque tâche pendant l'exécution. |
| 4:30-6:00 | **Le code** : un extrait d'ingestion (API REST), la jointure Spark, le ML (baseline vs +météo, résidu). |
| 6:00-8:30 | **Kibana** (localhost:5601) : le dashboard. Heatmap du résidu, **graphe effet pluie**, filtre par type d'étape (montrer l'effet quand on isole les sprints), météo du jour. |
| 8:30-9:30 | **Résultat** : le dénivelé domine, la pluie coûte ~0,65 km/h. Insister sur la rigueur (résidu, train/test). |
| 9:30-10:00 | **Bilan** : barème couvert + pistes d'amélioration. Conclusion. |

**Conseils** : répéter une fois pour tenir le temps ; pré-lancer le DAG avant
d'enregistrer (le cache rend la 2ᵉ exécution rapide) ; zoomer sur les captures.

---

## ✅ Checklist livrables
- [ ] Rapport PDF (≤ 10 pages) — suivre le plan ci-dessus
- [ ] Vidéo (≤ 10 min) — suivre le script ci-dessus
- [ ] ZIP du code = ce dépôt (`git archive` ou export GitHub)
