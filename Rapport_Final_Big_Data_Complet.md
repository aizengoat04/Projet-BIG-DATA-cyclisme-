# RAPPORT DE PROJET : ARCHITECTURE BIG DATA END-TO-END
## Sujet : Normalisation des Performances Cyclistes par l'Analyse Aérodynamique

**Étudiant :** Kevin  
**Date :** 31 Mai 2026  
**Cours :** Ingénierie des Données & Big Data  

---

# SOMMAIRE

1.  **INTRODUCTION** ...................................................................... Page 3
2.  **OBJECTIFS DU PROJET** .............................................................. Page 4
    2.1. Objectif Métier : La "Puissance Pure" ............................................ Page 4
    2.2. Objectifs Techniques ............................................................. Page 4
3.  **ARCHITECTURE DU DATA LAKE** ........................................................ Page 5
    3.1. Couche RAW (Brute) ............................................................... Page 5
    3.2. Couche FORMATTED (Technique) ..................................................... Page 5
    3.3. Couche USAGE (Valeur Ajoutée) .................................................... Page 6
4.  **STACK TECHNIQUE ET INFRASTRUCTURE** ................................................. Page 7
    4.1. Conteneurisation via Docker ...................................................... Page 7
    4.2. Orchestration via Apache Airflow ................................................. Page 7
5.  **LE PIPELINE DE DONNÉES (ETL)** ..................................................... Page 8
    5.1. Ingestion Multi-Sources (APIs) ................................................... Page 8
    5.2. Transformation Distribuée via Spark ............................................... Page 8
    5.3. Indexation Elasticsearch ......................................................... Page 9
6.  **RÉSOLUTION DES DIFFICULTÉS TECHNIQUES** ............................................. Page 10
7.  **VISUALISATION ET ANALYSE (KIBANA)** ................................................ Page 11
8.  **CONCLUSION** ....................................................................... Page 12

---

## 1. INTRODUCTION

Dans le monde du cyclisme professionnel et amateur, la vitesse brute n'est pas toujours le reflet fidèle de la performance physique. Un cycliste roulant à 40 km/h avec un vent de dos de 20 km/h fournit un effort bien moindre qu'un cycliste roulant à 30 km/h face à une tempête. De même, l'altitude et la température modifient la densité de l'air, impactant directement la résistance aérodynamique.

Ce projet propose une solution technologique complète pour **normaliser ces performances**. En croisant des données issues d'objets connectés (Strava) avec des données météorologiques (OpenWeatherMap), nous avons construit un pipeline capable de calculer un score de "Puissance Pure". Ce score permet de comparer des sorties réalisées dans des conditions environnementales totalement différentes.

---

## 2. OBJECTIFS DU PROJET

### 2.1. Objectif Métier : La "Puissance Pure"
Le but est d'isoler la capacité physique réelle du sportif. Pour cela, nous appliquons un modèle physique au sein de notre moteur de calcul :
-   **Calcul de la densité de l'air ($\rho$) :** Utilisation de la pression atmosphérique et de la température pour déterminer la "viscosité" de l'air traversé.
-   **Calcul de la traînée aérodynamique :** Utilisation de la formule {drag} = 0.5 \cdot \rho \cdot v^3 \cdot C_d \cdot A$.
-   **Correction par le vent :** Ajustement du vecteur vitesse par rapport à la vitesse et direction du vent.

### 2.2. Objectifs Techniques
Le projet doit démontrer la maîtrise des outils modernes du Big Data :
-   **Automatisation :** Aucun déclenchement manuel ne doit être nécessaire.
-   **Scalabilité :** Utilisation de Spark pour permettre le traitement de millions d'activités.
-   **Monitoring :** Suivi visuel de l'état de santé du pipeline.

---

## 3. ARCHITECTURE DU DATA LAKE

Nous avons implémenté une architecture de stockage structurée pour répondre aux standards de l'industrie (Méthode Medallion).

### 3.1. Couche RAW (Bronze)
Les données sont ingérées depuis les APIs au format JSON. Elles sont stockées de manière immuable avec un partitionnement temporel (ex: data/raw/activities/2026-05-31/). Cette couche permet la reproductibilité totale des calculs en cas d'erreur dans les phases suivantes.

### 3.2. Couche FORMATTED (Silver)
Les fichiers JSON, lourds et peu structurés, sont convertis par Spark en format **Parquet**. Le format Parquet est un stockage colonnaire compressé qui réduit drastiquement les temps de lecture. Lors de cette étape, nous opérons un nettoyage strict (Casting des types, renommage des colonnes, normalisation UTC des dates).

### 3.3. Couche USAGE (Gold)
C'est la couche finale où s'opère la jointure entre les tables d'activités et les tables météo. Les KPIs métier y sont injectés. C'est cette couche qui alimente directement nos outils de Business Intelligence (Kibana).

---

## 4. STACK TECHNIQUE ET INFRASTRUCTURE

### 4.1. Conteneurisation via Docker
Le projet repose sur une infrastructure multi-services orchestrée par **Docker Compose**. Cela garantit que le projet peut être déployé sur n'importe quel serveur en quelques secondes. Les services inclus sont :
-   **Airflow (Webserver, Scheduler, Worker, Triggerer) :** Le cerveau du projet.
-   **PostgreSQL :** Base de données pour les métadonnées Airflow.
-   **Redis :** Broker de messages pour la gestion des tâches.
-   **Elasticsearch :** Moteur de recherche et de stockage pour les résultats finaux.
-   **Kibana :** Interface de visualisation.

### 4.2. Orchestration via Apache Airflow
Le pipeline est défini sous forme de code (DAG - Directed Acyclic Graph). Nous avons configuré une planification toutes les 15 minutes pour assurer une mise à jour quasi-réelle des performances après chaque sortie.

---

## 5. LE PIPELINE DE DONNÉES (ETL)

### 5.1. Ingestion Multi-Sources
-   **Strava API :** Récupération de la vitesse moyenne, distance, temps de déplacement et coordonnées GPS. Gestion du cycle de vie des jetons via OAuth2 Refresh Token.
-   **OpenWeatherMap API :** Récupération de la température, pression atmosphérique, vitesse du vent et direction du vent à Paris.

### 5.2. Transformation Distribuée via Spark
Spark est le coeur du calcul. Le script combine_data.py réalise une jointure complexe entre les flux de données. Le calcul de la densité de l'air est dynamique : une chute de température de 10°C augmente la densité de l'air, ce qui est pris en compte par Spark pour ajuster le score de puissance finale.

### 5.3. Indexation Elasticsearch
Une fois les fichiers Parquet générés, un script Python utilise l'API Bulk d'Elasticsearch pour "pousser" les documents. L'indexation est optimisée pour permettre des recherches instantanées sur des années de données sportives.

---

## 6. RÉSOLUTION DES DIFFICULTÉS TECHNIQUES

Le développement a été marqué par plusieurs défis techniques majeurs, caractéristiques des environnements Big Data hybrides (Windows/Linux) :

1.  **Conflit d'interpréteur Python :** Airflow Docker (Linux) attendait python3 alors que les scripts utilisaient le lanceur Windows py. Solution : Harmonisation du code pour cibler les environnements Linux conteneurisés.
2.  **Absence de JVM dans Airflow :** PySpark nécessite Java pour fonctionner. L'image Docker standard ne le contenait pas. Solution : Création d'un **Dockerfile personnalisé** basé sur Airflow 2.9.2, ajoutant openjdk-17-jre-headless.
3.  **Gestion des montages de volumes :** Docker ne voyait pas le dossier projet. Solution : Migration du projet à l'intérieur du dossier /opt/airflow/dags/ pour une visibilité totale par le moteur d'orchestration.
4.  **Permissions Spark :** Des erreurs d'écriture survenaient lors de l'écrasement des données. Solution : Mise en place d'une procédure de nettoyage automatique des dossiers de sortie avant chaque exécution.

---

## 7. VISUALISATION ET ANALYSE (KIBANA)

Le Dashboard Kibana permet d'interpréter les résultats de manière graphique :
-   **Courbe de corrélation :** Permet de visualiser si le "Pure Power Score" reste constant alors que les conditions météo fluctuent.
-   **Analyse de la perte aérodynamique :** Un graphique en barres montre la puissance consommée par l'air en fonction de la vitesse.
-   **Impact géographique :** Une carte montre les lieux des activités avec l'index d'effort associé.

---

## 8. CONCLUSION

Ce projet démontre qu'une architecture Big Data robuste permet de transformer des données brutes issues d'objets connectés en informations à haute valeur ajoutée. L'utilisation combinée de Docker, Airflow, Spark et de la stack ELK constitue une base solide pour n'importe quel pipeline industriel de traitement de données. Le score de "Puissance Pure" calculé offre une perspective nouvelle sur l'entraînement sportif, en éliminant le "bruit" environnemental pour se concentrer sur l'athlète.

---

## ANNEXES : CAPTURES D'ÉCRAN À INSÉRER

1.  **[SCREENSHOT_AIRFLOW_DAG] :** Montrer le graphe complet avec ses 5 étapes au vert.
2.  **[SCREENSHOT_SPARK_RESULT] :** Montrer le tableau Spark avec les colonnes 'pure_power_score'.
3.  **[SCREENSHOT_DOCKER] :** Montrer la liste des conteneurs actifs (ES, Kibana, Airflow).
4.  **[SCREENSHOT_KIBANA_INDEX] :** Montrer la page 'Data Views' avec l'index 'cycling-performances'.
5.  **[SCREENSHOT_KIBANA_DASHBOARD] :** Montrer le graphique final Vitesse vs Puissance.
