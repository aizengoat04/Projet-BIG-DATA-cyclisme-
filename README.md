# Projet Big Data : Analyse de Performance Cycliste & Aérodynamisme

## 📌 Synopsis
Ce projet a pour but de mettre en place une **architecture de données end-to-end**.L'objectif est de créer un pipeline complet allant de l'ingestion de données brutes à l'exposition de résultats analysés via un tableau de bord.

Le sujet choisi est la **normalisation des performances cyclistes** : nous croisons des données de performance physique avec des données météorologiques pour isoler l'impact de l'environnement (vent, pression) sur la vitesse réelle.

---

## 🏗️ Architecture du Data Lake
Le projet respecte une architecture **Datalake** pour garantir une structure de données propre et des pipelines partageables.

### 1. Ingestion (Python)
* **Source 1 (Performance) :** Extraction des données de segments et de vitesse via l'API REST de Strava (ou API-Sports).
* **Configuration Strava :** le script d'ingestion nécessite `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET` et `STRAVA_REFRESH_TOKEN` dans l'environnement.
* **Scope requis :** l'application Strava doit être réautorisée avec `activity:read` ou `activity:read_all`, sinon l'API renvoie une erreur d'autorisation sur `/athlete/activities`.
* **Source 2 (Environnement) :** Extraction des conditions météo (vent, température) via l'API OpenWeatherMap.
* **Stockage :** Les données sont stockées localement (ou sur S3) dans le dossier `data/raw/` au format JSON/CSV.

### 2. Formatage & Normalisation (Spark / Parquet)
* Conversion des fichiers bruts en format **Parquet** pour optimiser l'analyse.
* Nettoyage des colonnes et normalisation des dates en format **UTC**.
* Calculs réalisés via **Spark** pour assurer la scalabilité du traitement.

### 3. Combinaison & Valeur Ajoutée
* **Jointure :** Croisement des deux sources pour corréler la vitesse du cycliste avec le vecteur vent au moment précis de l'effort.
* **KPI (Vitesse Normalisée) :** Calcul de la puissance nécessaire pour vaincre la traînée aérodynamique :
$$P_{drag} = \frac{1}{2} \cdot \rho \cdot v^3 \cdot C_d \cdot A$$
* Génération d'un index d'efficacité corrigé par les facteurs environnementaux.

### 4. Indexation & Visualisation
* Les données transformées sont indexées dans **Elasticsearch**.
* Un tableau de bord **Kibana** expose les résultats finaux aux utilisateurs (Heatmaps de performance, graphiques de corrélation vent/vitesse).

---

## 🛠️ Stack Technique
| Composant | Technologie |
| :--- | :--- |
| **Orchestration** | **Apache Airflow** (1 seul DAG pour tout le pipeline) |
| **Calcul / Transformation** | **Apache Spark** (ou DBT) |
| **Stockage** | [cite_start]Système de fichiers local (hiérarchie Datalake respectée) |
| **Indexation** | [cite_start]**Elasticsearch** |
| **Visualisation** | [cite_start]**Kibana** |

---

## 📂 Hiérarchie du Datalake
Le projet respecte scrupuleusement la convention de nommage suivante:
```text
data/
├── raw/            # Données brutes de l'API (JSON/CSV)
├── formatted/      # Données nettoyées et typées (Parquet)
└── usage/          # Données combinées avec KPIs finaux
```

---

## 🚀 Lancement du projet
Pour exécuter le pipeline complet (ingestion -> transformation -> indexation) en une seule fois:

1.  Assurez-vous que votre instance **Elasticsearch/Kibana** est active.
2.  Placez vos scripts de jobs dans le dossier d'Airflow.
3.  Lancez le DAG Airflow dédié : `big_data_cycling_pipeline`.

---

## 🎥 Livrables
* **Code :** Contenu dans ce dépôt ZIP.
* **Rapport PDF :** Explication détaillée de l'architecture (max 10 pages).
* **Vidéo :** Démonstration du dashboard et du fonctionnement du pipeline.
