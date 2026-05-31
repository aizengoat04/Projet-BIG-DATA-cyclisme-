# Rapport de Projet Big Data : Analyse de Performance Cycliste & Aérodynamisme
**Étudiant : Kevin**  
**Date : 31 Mai 2026**

---

## 1. Introduction
Ce projet vise à mettre en place un pipeline de données "End-to-End" pour analyser les performances des cyclistes. L'objectif principal est de calculer un score de **"Puissance Pure"**, qui normalise la performance physique en isolant les facteurs environnementaux tels que la vitesse du vent, la direction du vent et la densité de l'air (liée à la température et la pression atmosphérique).

## 2. Architecture du Data Lake
Le projet suit une architecture de Data Lake organisée en trois couches distinctes pour garantir l'intégrité et la traçabilité des données :

*   **Couche RAW (Brute) :** Stockage des réponses JSON immuables provenant des APIs Strava (activités) et OpenWeatherMap (météo).
*   **Couche FORMATTED (Technique) :** Données nettoyées, typées et converties au format Parquet via Apache Spark.
*   **Couche USAGE (Métier) :** Données enrichies des KPIs finaux (Puissance de traînée, Densité de l'air, Score de Puissance Pure).

## 3. Pipeline de Données (ETL)

### 3.1 Ingestion (Python & REST APIs)
L'ingestion est réalisée par deux scripts Python automatisés :
- extract_activities.py : Utilise l'authentification OAuth2 (Refresh Token) pour récupérer les activités Strava.
- extract_weather.py : Récupère les conditions météo en temps réel pour le lieu de l'activité.

### 3.2 Transformation (Apache Spark)
Le moteur Spark est utilisé pour :
1.  **Le nettoyage :** Filtrage des colonnes et normalisation des dates.
2.  **Le modèle physique :** 
    - Calcul de la densité de l'air (Rho) via la loi des gaz parfaits.
    - Calcul de la puissance perdue par traînée aérodynamique.
    - Calcul du **Pure Power Score** : Correction de la puissance en fonction du ratio vent/vitesse.

### 3.3 Orchestration (Apache Airflow)
L'ensemble du pipeline est orchestré par un DAG (ig_data_cycling_pipeline) s'exécutant toutes les 15 minutes. Il assure la dépendance entre les tâches : Ingestion -> Formatage -> Calcul -> Indexation.

## 4. Indexation et Visualisation (ELK Stack)
Les résultats finaux sont indexés dans **Elasticsearch** via un script dédié utilisant l'API Bulk pour garantir la performance. **Kibana** est utilisé pour créer des tableaux de bord interactifs permettant de corréler l'effort physique avec les conditions météo.

---

## 5. Difficultés rencontrées et Solutions

| Difficulté | Cause | Solution |
| :--- | :--- | :--- |
| **Compatibilité Windows/Docker** | Airflow Docker (Linux) ne reconnaissait pas les commandes Windows (py). | Migration du projet dans le dossier dags et passage à python3. |
| **Absence de Java dans Docker** | Spark nécessite une JVM, absente de l'image Airflow standard. | Création d'un Dockerfile personnalisé installant openjdk-17. |
| **Permissions de fichiers** | Conflit d'écriture entre l'utilisateur Windows et l'utilisateur Docker. | Nettoyage manuel des dossiers et uniformisation des accès via Docker. |
| **Connectivité Réseau Docker** | Airflow ne parvenait pas à joindre Elasticsearch sur localhost. | Utilisation de l'adresse DNS interne Docker http://elasticsearch:9200. |

---

## 6. Guide des Captures d'Écran (Pour le rapport)

1.  **Vue Graphique Airflow :** Montrer le DAG avec ses 5 bulles vertes (Preuve de l'orchestration).
2.  **Code Spark (Modèle Physique) :** Capture du script combine_data.py sur la partie calcul des watts.
3.  **Structure du Data Lake :** Capture de l'arborescence des dossiers raw/, formatted/, usage/.
4.  **Dashboard Kibana :** 
    - Le graphique "Vitesse vs Puissance Pure".
    - Le nuage de points "Vent vs Perte de Watts".
5.  **Docker Desktop :** Capture montrant les conteneurs (Airflow, Postgres, Redis, ES, Kibana) tous actifs.
