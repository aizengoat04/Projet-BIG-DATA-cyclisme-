# Projet Big Data : Analyse de Performance Cycliste & Aérodynamisme

## 📌 Synopsis
[cite_start]Ce projet a pour but de mettre en place une **architecture de données end-to-end**[cite: 3]. [cite_start]L'objectif est de créer un pipeline complet allant de l'ingestion de données brutes à l'exposition de résultats analysés via un tableau de bord[cite: 3, 11].

[cite_start]Le sujet choisi est la **normalisation des performances cyclistes** : nous croisons des données de performance physique avec des données météorologiques pour isoler l'impact de l'environnement (vent, pression) sur la vitesse réelle[cite: 4, 93].

---

## 🏗️ Architecture du Data Lake
[cite_start]Le projet respecte une architecture **Datalake** pour garantir une structure de données propre et des pipelines partageables[cite: 5].

### 1. Ingestion (Python)
* [cite_start]**Source 1 (Performance) :** Extraction des données de segments et de vitesse via l'API REST de Strava (ou API-Sports)[cite: 8, 82].
* [cite_start]**Source 2 (Environnement) :** Extraction des conditions météo (vent, température) via l'API OpenWeatherMap[cite: 8, 82].
* [cite_start]**Stockage :** Les données sont stockées localement (ou sur S3) dans le dossier `data/raw/` au format JSON/CSV[cite: 35, 77, 79].

### 2. Formatage & Normalisation (Spark / Parquet)
* [cite_start]Conversion des fichiers bruts en format **Parquet** pour optimiser l'analyse[cite: 88, 89].
* [cite_start]Nettoyage des colonnes et normalisation des dates en format **UTC**[cite: 89, 144].
* [cite_start]Calculs réalisés via **Spark** pour assurer la scalabilité du traitement[cite: 13, 90].

### 3. Combinaison & Valeur Ajoutée
* [cite_start]**Jointure :** Croisement des deux sources pour corréler la vitesse du cycliste avec le vecteur vent au moment précis de l'effort[cite: 10, 93].
* **KPI (Vitesse Normalisée) :** Calcul de la puissance nécessaire pour vaincre la traînée aérodynamique :
$$P_{drag} = \frac{1}{2} \cdot \rho \cdot v^3 \cdot C_d \cdot A$$
* [cite_start]Génération d'un index d'efficacité corrigé par les facteurs environnementaux[cite: 94, 144].

### 4. Indexation & Visualisation
* [cite_start]Les données transformées sont indexées dans **Elasticsearch**[cite: 11, 106].
* [cite_start]Un tableau de bord **Kibana** expose les résultats finaux aux utilisateurs (Heatmaps de performance, graphiques de corrélation vent/vitesse)[cite: 11, 106, 125].

---

## 🛠️ Stack Technique
| Composant | Technologie |
| :--- | :--- |
| **Orchestration** | [cite_start]**Apache Airflow** (1 seul DAG pour tout le pipeline) [cite: 33, 74] |
| **Calcul / Transformation** | [cite_start]**Apache Spark** (ou DBT) [cite: 13, 36, 90] |
| **Stockage** | [cite_start]Système de fichiers local (hiérarchie Datalake respectée) [cite: 37, 77, 79] |
| **Indexation** | [cite_start]**Elasticsearch** [cite: 31, 105] |
| **Visualisation** | [cite_start]**Kibana** [cite: 31, 52] |

---

## 📂 Hiérarchie du Datalake
[cite_start]Le projet respecte scrupuleusement la convention de nommage suivante[cite: 79, 144]:
```text
data/
├── raw/            # Données brutes de l'API (JSON/CSV)
├── formatted/      # Données nettoyées et typées (Parquet)
└── usage/          # Données combinées avec KPIs finaux
```

---

## 🚀 Lancement du projet
[cite_start]Pour exécuter le pipeline complet (ingestion -> transformation -> indexation) en une seule fois[cite: 144]:

1.  [cite_start]Assurez-vous que votre instance **Elasticsearch/Kibana** est active[cite: 106].
2.  [cite_start]Placez vos scripts de jobs dans le dossier d'Airflow[cite: 80].
3.  [cite_start]Lancez le DAG Airflow dédié : `big_data_cycling_pipeline`[cite: 74].

---

## 🎥 Livrables
* [cite_start]**Code :** Contenu dans ce dépôt ZIP[cite: 137].
* [cite_start]**Rapport PDF :** Explication détaillée de l'architecture (max 10 pages)[cite: 137].
* [cite_start]**Vidéo :** Démonstration du dashboard et du fonctionnement du pipeline[cite: 137].
