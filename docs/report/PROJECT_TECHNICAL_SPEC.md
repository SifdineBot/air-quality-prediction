# Spécification Technique Complète — Projet *Surveillance et prédiction de la qualité de l'air en zone urbaine*

> **Usage :** Document de référence exhaustif destiné à la rédaction du rapport technique et à la préparation de la soutenance. Il distingue clairement ce qui est **déjà implémenté dans le dépôt** (`[IMPLÉMENTÉ]`) de ce qui est **en cours ou attendu à la fin du projet** (`[EN COURS]` / `[ATTENDU À LA FIN]`).

---

## 1. Informations générales & Cahier des charges

- **Titre du projet :** Surveillance et prédiction de la qualité de l'air en zone urbaine
- **Établissement :** ENSA Marrakech
- **Module :** Intelligence Artificielle et Big Data
- **Encadrant :** Pr. Hamada El Kabtane
- **Domaine :** Smart City, Data Science, Big Data, Intelligence Artificielle et Environnement
- **Dépôt GitHub :** `https://github.com/SifdineBot/air-quality-prediction`
- **Durée indicative :** 8 à 9 semaines (`S1` à `S8`)

### 1.1 Équipe projet (4 membres)

| Membre | Rôle | Périmètre technique | Dossier dédié | Statut actuel |
| :--- | :--- | :--- | :--- | :--- |
| **Elmahdi Ammari** | Personne 1 — Data Engineering | Collecte et acquisition des données | `data_collection/` | `[IMPLÉMENTÉ]` (mergé dans `main`) |
| **Mouatassem Andahmou** | Personne 2 — Big Data Engineering | Traitement distribué PySpark & stockage PostgreSQL | `big_data/`, `scripts/` | `[IMPLÉMENTÉ]` (`run_spark_pipeline.py` exécuté : 17 544 lignes) |
| **Amine Nouali** | Personne 3 — Machine Learning Engineer | EDA, feature engineering, modèles IA & API de prédiction | `machine_learning/` | `[IMPLÉMENTÉ]` (12 modèles `.joblib` entraînés) |
| **Ayoub Anlouf** | Personne 4 — Frontend & Integration Lead | Dashboard Streamlit, visualisation, alertes, intégration & tests | `dashboard/`, `tests/`, `docs/` | `[IMPLÉMENTÉ]` (`app.py` intégré + tests 2/2 OK) |

### 1.2 Objectifs et périmètre fonctionnel (5 piliers)

1. **Collecte des données :** Polluants (`PM2.5`, `PM10`, `NO2`, `O3`, `CO`, `SO2`) + météorologie (`température`, `humidité`, `vitesse et direction du vent`, `pression atmosphérique`, `précipitations`).
2. **Traitement et stockage Big Data :** Nettoyage, traitement des valeurs manquantes/aberrantes, normalisation, fusion pollution + météo via **Apache Spark / PySpark**, stockage structuré dans **PostgreSQL**.
3. **Surveillance de la qualité de l'air :** Tableau de bord interactif affichant niveaux actuels, indice AQI, évolution temporelle, heures de pic et carte géographique.
4. **Prédiction de la qualité de l'air :** Modèles IA anticipant `PM2.5`, `PM10` et `NO2` sur un horizon de **1 h à 24 h**, évalués chronologiquement (`MAE`, `RMSE`, `R²`).
5. **Système d'alertes :** Détection automatique des dépassements de seuils (mesures actuelles et prédictions) avec polluant, valeur, seuil, horodatage et zone concernée.

---

## 2. Arborescence complète du dépôt (`air-quality-prediction/`)

```text
air-quality-prediction/
├── .gitignore
├── README.md
├── requirements.txt
├── data/
│   ├── README.md
│   ├── raw/                        # MY1_<year>.csv, weather_MY1_<year>.json (ignorés par Git)
│   └── processed/                  # air_quality_clean.csv (ignoré par Git, généré par P2)
├── data_collection/                # [P1 — Elmahdi Ammari]
│   ├── README.md
│   ├── requirements.txt
│   ├── air_quality_api.py
│   ├── weather_api.py
│   ├── recent_collector.py
│   ├── collector.py
│   ├── inspect_data.py
│   └── test_collection.py
├── big_data/                       # [P2 — Mouatassem Andahmou]
│   ├── preprocessing.py            # Nettoyage et parsing Pandas (référence)
│   ├── spark_pipeline.py           # Pipeline PySpark distribué (47 stages)
│   └── database.py                 # Schéma PostgreSQL (stations, air_quality_hourly)
├── scripts/                        # [P2 — Mouatassem Andahmou]
│   ├── run_spark_pipeline.py       # Lance le job PySpark -> Parquet
│   ├── export_dataset.py           # Exporte Parquet -> air_quality_dataset.csv
│   ├── load_database.py / verify_database.py
│   └── compare_spark_pandas.py / compare_spark_filled.py
├── machine_learning/               # [P3 — Amine Nouali]
│   ├── __init__.py
│   ├── features.py                 # Feature engineering + alias colonnes P2
│   ├── eda.py
│   ├── train.py
│   ├── evaluate.py
│   ├── predict.py                  # predict_pollution() + API FastAPI
│   ├── models/                     # 12 modèles .joblib (pm25, pm10, no2 × h=1,6,12,24)
│   └── reports/                    # eda/, evaluation/, results_<target>_h<horizon>.csv
├── dashboard/                      # [P4 — Ayoub Anlouf]
│   ├── app.py
│   ├── pages/
│   └── components/
│       ├── data_loader.py          # Charge PostgreSQL ou Parquet/CSV + modèles ML
│       ├── mock_data.py            # Repli synthétique si données absentes
│       ├── metrics.py              # Classification AQI US-EPA + moteur d'alertes
│       ├── charts.py               # Graphiques Plotly (évolution, pics horaires, météo, prévisions)
│       └── map_view.py             # Carte Folium OpenStreetMap
├── tests/
│   └── test_integration.py         # Tests d'intégration bout-en-bout (AQ-46)
└── docs/
    ├── architecture/
    │   └── interface_contracts.md  # Contrats PostgreSQL & ML définis en S1
    └── report/
```

---

## 3. Gestion de projet, Git & Trello `[IMPLÉMENTÉ]`

- **Tableau Trello (`Urban Air Quality Monitoring & Prediction`) :** 7 listes (`S1-S2: Setup & Data Collection`, `S3: Big Data & Storage`, `S4-S5: Machine Learning`, `S6-S7: Dashboard & Integration`, `S8: Docs & Presentation`, `In Progress`, `Done`) et **18 tickets** (`AQ-01` à `AQ-51`).
- **Workflow Git :** Branches dédiées par fonctionnalité/membre (`data-collection-elmahdi`, `feature/big-data-pipeline`, `feature/ml-amine`, `feat/dashboard`) fusionnées par Pull Requests vers `main`.
- **Contrats d'interface (`docs/architecture/interface_contracts.md`) :** Rédigés dès S1 pour découpler le développement des 4 couches.

---

## 4. Couche 1 : Collecte et acquisition des données (`data_collection/`) `[IMPLÉMENTÉ]`

**Responsable :** Elmahdi Ammari

### 4.1 Site et sources de données
- **Station cible :** **Londres — Marylebone Road** (code UK-AIR : `MY1`, coordonnées : `51.522530, -0.154611`).
- **Pollution (UK-AIR / Defra) :** `https://uk-air.defra.gov.uk/datastore/data_files/site_data/MY1_<year>.csv`
  - Colonnes exactes vérifiées par `inspect_data.py` :
    - `Date`, `time`
    - `PM<sub>2.5</sub> particulate matter (Hourly measured)` (`µg/m³`)
    - `PM<sub>10</sub> particulate matter (Hourly measured)` (`µg/m³`)
    - `Nitrogen dioxide` (`NO2`, `µg/m³`)
    - `Ozone` (`O3`, `µg/m³`)
    - `Carbon monoxide` (`CO`, `mg/m³`)
    - `Sulphur dioxide` (`SO2`, `µg/m³`)
  - Particularités du format : 4 lignes de métadonnées en en-tête avant les colonnes, dates au format `DD-MM-YYYY` (filtrées par regex `\d{2}-\d{2}-\d{4}`), heures en **GMT** étiquetées par fin d'heure (où `24:00` correspond à `00:00` le lendemain), valeurs manquantes brutes préservées.
- **Météorologie (Open-Meteo Historical Weather API) :** `https://archive-api.open-meteo.com/v1/archive`
  - Paramètres requête : `latitude=51.522530`, `longitude=-0.154611`, `timezone="UTC"`, `temperature_unit="celsius"`, `wind_speed_unit="ms"`, `precipitation_unit="mm"`.
  - Variables (`WEATHER_VARIABLES`) : `temperature_2m` (°C), `relative_humidity_2m` (%), `wind_speed_10m` (m/s), `wind_direction_10m` (°), `surface_pressure` (hPa), `precipitation` (mm).

### 4.2 Détail des modules Python
- `air_quality_api.py` : `download_pollution_data(year: int) -> Path` — télécharge `data/raw/MY1_<year>.csv` (`timeout=(15, 120)`).
- `weather_api.py` : `download_weather_data(year: int) -> Path` — télécharge `data/raw/weather_MY1_<year>.json`, vérifie l'intégrité du nombre d'heures attendues (`((end_date - start_date).days + 1) * 24`) et la présence des 6 variables.
- `recent_collector.py` :
  - `configure_logging()` : écrit dans `logs/collection.log` et la console.
  - `collect_with_retries(label, download_function, year)` : jusqu'à `MAX_ATTEMPTS = 3` tentatives sur `Timeout`, `ConnectionError` et codes HTTP `{408, 429, 500, 502, 503, 504}` avec délai croissant (`5 * attempt` ou `Retry-After`) ; aucune nouvelle tentative sur `404` ou erreur de fichier/validation.
  - `collect_recent_data()` : sélectionne l'année de `(now_utc - 1 day)` (gère le 1er janvier) et exécute pollution et météo indépendamment.
- `collector.py` : CLI principale avec `--mode historical` (années `2024`, `2025`), `--mode recent` et `--repeat-hours <N>`.
- `inspect_data.py` : valide les colonnes attendues, compte les lignes horaires et calcule le taux de valeurs manquantes par polluant.
- `test_collection.py` : **6 tests unitaires (`unittest.TestCase` dans `CollectionTests`)** avec `unittest.mock` :
  1. `test_timeout_then_success` : 1er appel lève `requests.Timeout`, 2e réussit (`time.sleep(5)` appelé 1 fois).
  2. `test_stops_after_three_timeouts` : échoue après `MAX_ATTEMPTS = 3` (`sleep` appelé 2 fois).
  3. `test_404_is_not_retried` : erreur HTTP `404` non réessayée (`sleep` jamais appelé).
  4. `test_weather_runs_even_if_pollution_fails` : l'échec de `Pollution` n'empêche pas `Weather` de s'exécuter (`return_code = 1`).
  5. `test_repeat_continues_after_a_failed_run` : `--mode recent --repeat-hours 24` continue après un échec (`sleep(86400)`).
  6. `test_january_first_collects_previous_year` : au `2027-01-01 UTC`, collecte l'année `2026`.
- **Commandes CLI :**
  - `python data_collection/collector.py --mode historical`
  - `python data_collection/collector.py --mode recent [--repeat-hours 24]`
  - `python data_collection/inspect_data.py --year 2025`
  - `python -m unittest discover -s data_collection -p test_collection.py -v`

---

## 5. Couche 2 : Big Data, traitement et stockage (`big_data/`) `[EN COURS / ATTENDU]`

**Responsable :** Mouatassem Andahmou (avec contribution d'Ayoub Anlouf sur le schéma DB)

### 5.1 Traitement distribué avec Apache Spark / PySpark (`spark_pipeline.py`, `preprocessing.py`) `[ATTENDU]`
Le pipeline PySpark doit :
1. Lire `data/raw/MY1_<year>.csv` (en ignorant les 4 lignes d'en-tête et les lignes non-mesures) et `data/raw/weather_MY1_<year>.json`.
2. Convertir les dates `DD-MM-YYYY` et corriger les heures `24:00` en `00:00` du jour suivant, puis aligner pollution (GMT) et météo (UTC) sur une grille horaire commune.
3. Traiter les valeurs manquantes et détecter/traiter les valeurs aberrantes, normaliser les noms de colonnes (`timestamp`, `station` / `station_id`, `pm25`, `pm10`, `no2`, `o3`, `co`, `so2`, `temperature`, `humidity`, `wind_speed`, `wind_direction`, `pressure`, `precipitation`).
4. Effectuer la jointure pollution + météo et exporter le jeu propre vers **`data/processed/air_quality_clean.csv`** (chemin attendu par défaut par `machine_learning/features.py`).

### 5.2 Stockage relationnel PostgreSQL (`big_data/database.py`) `[IMPLÉMENTÉ]`
Dans `big_data/database.py` (évolution du contrat initial), deux tables principales structurent la base :

| Table | Colonnes & Types | Rôle |
| :--- | :--- | :--- |
| **`stations`** | `station_id TEXT (PK)`, `name TEXT`, `latitude DOUBLE PRECISION`, `longitude DOUBLE PRECISION`, `station_type TEXT` | Référentiel des sites (`MY1`, `London Marylebone Road`, `51.5225, -0.1546`, `Urban traffic`) |
| **`air_quality_hourly`** | `station_id TEXT (FK)`, `timestamp TIMESTAMPTZ`, `PRIMARY KEY (station_id, timestamp)` + `*_ugm3`, `*_ugm3_filled`, `*_ugm3_imputed`, `*_quality_flag`, `*_status` pour 6 polluants + 8 colonnes météo | Mesures horaires nettoyées et fusionnées (index sur `timestamp`) |

- Chargement idempotent en transaction unique via `load_parquet()` (`DELETE` par station + `execute_values`).
- Les prédictions sont servies à la volée via `predict_pollution()` (et une table `predictions` peut être ajoutée si archivage souhaité).

### 5.3 Métriques Big Data observées (`air_quality_dataset.parquet` / `.csv`)
- **Période couverte :** `2024-01-01 01:00 UTC` à `2026-01-01 00:00 UTC`
- **Volume final :** `17 544` lignes horaires × `45` colonnes (aucun doublon, aucune heure manquante)
- **Temps d'exécution du pipeline PySpark (`run_spark_pipeline.py`) :** `282 s` (local[*], 47 stages)
- **Valeurs manquantes après interpolation courte (`<= 3 h`, `_ugm3_filled`) :**
  - `CO`: `9.44 %` (`15 887` valides) | `PM10`: `5.23 %` (`16 626` valides) | `PM2.5`: `3.16 %` (`16 990` valides) | `NO2`: `3.07 %` (`17 005` valides) | `O3`: `2.94 %` (`17 028` valides) | `SO2`: `1.84 %` (`17 222` valides) | Météo : `0.00 %` (`17 544` valides).

---

## 6. Couche 3 : Intelligence Artificielle et Prédiction (`machine_learning/`) `[CODE IMPLÉMENTÉ / ENTRAÎNEMENT ATTENDU]`

**Responsable :** Amine Nouali

### 6.1 Préparation et Feature Engineering (`features.py`) `[IMPLÉMENTÉ]`
- **`prepare_frame(df)` :** Normalise les noms de colonnes via un dictionnaire `ALIASES` (gère `pm2_5`, `pm2.5`, `temperature_2m`, `relative_humidity_2m`, `wind_speed_10m`, `surface_pressure`, `datetime`/`date`/`time`, `city`/`location`), rééchantillonne sur une grille horaire régulière (`resample("h").mean()`) et interpole uniquement les trous courts (`interpolate(limit=3)`).
- **`build_features(df, target="pm25", horizon=1, training=True)` :**
  - **Variables cycliques temporelles :** `hour_sin`, `hour_cos` (période 24), `dow_sin`, `dow_cos` (période 7), `month_sin`, `month_cos` (période 12), `is_weekend`.
  - **Retards (Lags) :** polluants à `1, 2, 3, 6, 12, 24` heures ; météo à `1, 3` heures.
  - **Statistiques glissantes et tendance :** moyenne et écart-type glissants de la cible sur `6h` et `24h` (`roll_mean6`, `roll_std6`, `roll_mean24`, `roll_std24`), plus variation horaire (`diff1`).
  - **Vecteur vent :** `wind_dir_sin`, `wind_dir_cos`.
  - Cible décalée : `<target>_t+<horizon>` (`horizon` de 1 à 24 h).

### 6.2 Analyse exploratoire (`eda.py`) `[IMPLÉMENTÉ]`
Génère dans `machine_learning/reports/eda/` : `describe.csv`, `missing.png`, `distributions.png`, `correlation.png`, `timeseries.png`, `seasonality.png` (moyenne par heure et jour de la semaine), `feature_correlation.png` et `top_features.csv`.

### 6.3 Entraînement, validation anti-leakage et évaluation (`train.py`, `evaluate.py`) `[IMPLÉMENTÉ]`
- **Split chronologique (`time_split`) :** 80 % entraînement (passé) / 20 % test (futur), sans mélange aléatoire, afin d'éviter toute fuite d'information temporelle (*data leakage*).
- **Modèles comparés :**
  1. **Baseline (persistance)** : $\hat{y}_{t+h} = y_t$.
  2. **LinearRegression** (dans un `Pipeline` avec `StandardScaler`).
  3. **RandomForestRegressor** (`n_estimators=200`, `random_state=42` ; grille `--tune` : `n_estimators: [100, 200, 400]`, `max_depth: [8, 12, 20, None]`, `min_samples_leaf: [1, 2, 5]`, `max_features: ["sqrt", 0.5, 1.0]`).
  4. **XGBRegressor** (`n_estimators=300`, `learning_rate=0.05`, `max_depth=6`, `subsample=0.8`, `colsample_bytree=0.8`, `random_state=42` ; grille `--tune` : `n_estimators: [200, 400, 600]`, `learning_rate: [0.01, 0.03, 0.05, 0.1]`, `max_depth: [3, 5, 7, 9]`, `subsample: [0.7, 0.85, 1.0]`, `colsample_bytree: [0.7, 0.85, 1.0]`).
- **Optimisation (`--tune`) :** `RandomizedSearchCV` (`n_iter=12`) avec `TimeSeriesSplit(n_splits=3)` optimisant `neg_root_mean_squared_error`.
- **Métriques :** `MAE`, `RMSE`, `R²` (`regression_metrics`).
- **Commandes CLI :**
  - `python machine_learning/eda.py --target pm25 --horizon 1`
  - `python machine_learning/train.py --target pm25 --horizon 1 [--tune]`
  - `python machine_learning/evaluate.py --target pm25 --horizon 1`
  - `uvicorn machine_learning.predict:app --port 8000`
- **Artefacts générés à l'entraînement :** `machine_learning/models/best_model_<target>_h<horizon>.joblib`, `machine_learning/reports/results_<target>_h<horizon>.csv`, et graphiques d'évaluation (`pred_vs_actual.png`, `scatter.png`, `residuals.png`, `feature_importance.png`, `feature_importance.csv`).

### 6.4 Interface de prédiction (`predict.py`) `[IMPLÉMENTÉ]`
- **Fonction Python :** `predict_pollution(history, horizon=1, target="pm25") -> Dict` (nécessite au moins ~24–30 heures d'historique propre consécutif pour calculer les lags et fenêtres glissantes). Retourne `target`, `horizon_hours`, `prediction`, `unit`, `category` (catégorie AQI US-EPA pour `pm25`), `based_on`, `forecast_for`, `model`, `model_metrics`.
- **API REST FastAPI :** `GET /health` et `POST /predict` (`PredictRequest`: `history`, `horizon`, `target`).

### 6.5 Résultats ML observés sur le dataset réel (`air_quality_dataset.csv`)

Split chronologique 80/20 (coupure fin août 2025, `~10 400` lignes train / `~2 600` lignes test) :

| Cible & Horizon | Modèle gagnant | MAE | RMSE | R² | Baseline (persistance) R² |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **`PM2.5` (h=1)** | **XGBoost (tuné)** | **2.349** | **3.316** | **0.629** | 0.520 |
| `PM2.5` (h=6) | LinearRegression | 3.318 | 4.781 | 0.235 | -0.118 |
| `PM2.5` (h=12) | LinearRegression | 3.668 | 5.196 | 0.106 | -0.339 |
| **`PM10` (h=1)** | **XGBoost** | **3.681** | **5.039** | **0.613** | 0.497 |
| `PM10` (h=6) | LinearRegression | 5.582 | 7.631 | 0.112 | -0.353 |
| **`NO2` (h=1)** | **XGBoost** | **4.355** | **6.318** | **0.808** | 0.726 |
| **`NO2` (h=6)** | **XGBoost** | **7.516** | **9.859** | **0.534** | -0.231 |
| `NO2` (h=12) | LinearRegression | 9.029 | 11.526 | 0.355 | -0.856 |
| `NO2` (h=24) | LinearRegression | 9.423 | 12.012 | 0.310 | -0.050 |

- **Variables les plus corrélées avec `pm25_t+1` (`eda.py`) :** `pm25_roll_mean6` (`0.806`), `pm25_lag1` (`0.785`), `pm25_lag2` (`0.744`), `pm25_lag3` (`0.703`), `pm25_roll_mean24` (`0.683`), `pm10` (`0.640`).
- **12 modèles `.joblib` entraînés et sauvegardés** dans `machine_learning/models/` (`pm25`, `pm10`, `no2` × horizons `1, 6, 12, 24`).

---

## 7. Couche 4 : Dashboard, Visualisation et Intégration (`dashboard/`) `[UI IMPLÉMENTÉE / INTÉGRATION DB+ML ATTENDUE]`

**Responsable :** Ayoub Anlouf

### 7.1 Architecture modulaire Streamlit (`dashboard/`) `[IMPLÉMENTÉ]`
- `dashboard/app.py` : interface principale avec barre latérale de contrôle (sélection de la zone, du polluant, fenêtre temporelle `24h` / `72h` / `168h` / `336h`, horizon de prédiction `1h–24h`, et **seuils d'alerte configurables** pour les 6 polluants).
- `dashboard/components/metrics.py` :
  - `classify_pm25_aqi(pm25)` : classification US-EPA (`<=12.0: Good/green`, `<=35.4: Moderate/orange`, `<=55.4: Unhealthy (Sensitive)/darkorange`, `<=150.4: Unhealthy/red`, `<=250.4: Very Unhealthy/purple`, `>250.4: Hazardous/darkred`).
  - `DEFAULT_THRESHOLDS` : `pm25: 35.0 µg/m³`, `pm10: 50.0 µg/m³`, `no2: 40.0 µg/m³`, `o3: 100.0 µg/m³`, `co: 4.0 mg/m³`, `so2: 20.0 µg/m³`.
  - `detect_current_alerts()` & `detect_forecast_alerts()` : détection des dépassements de seuils sur les mesures actuelles **et** sur les prédictions (`source`, `station_id`, `zone_name`, `pollutant`, `value`, `threshold`, `unit`, `timestamp`, `severity` = `"High"` si `val > 1.5 * threshold` sinon `"Warning"`).
- `dashboard/components/charts.py` :
  - `build_temporal_chart()` : courbe Plotly d'évolution avec ligne de seuil en pointillés rouges.
  - `build_hourly_peak_chart()` : histogramme moyen par heure UTC identifiant les heures de pointe.
  - `build_weather_correlation_chart()` : nuage de points polluant vs variable météo (`temperature`, `humidity`, `wind_speed`, `pressure`, `precipitation`).
  - `build_forecast_chart()` : prévisions multi-polluants (`pm25_pred`, `pm10_pred`, `no2_pred`).
- `dashboard/components/map_view.py` : `build_pollution_map()` — carte **Folium** (`OpenStreetMap`, sans clé API) centrée sur Londres Marylebone Road (`51.522530, -0.154611`) avec marqueurs colorés selon l'AQI et infobulles détaillées.
- `dashboard/components/mock_data.py` : générateur synthétique aligné sur le schéma `MY1` permettant le développement et la validation UI avant la connexion PostgreSQL.

### 7.2 Intégration finale & Tests bout-en-bout (`AQ-45`, `AQ-46`) `[ATTENDU]`
1. Remplacer `mock_data.py` par des requêtes PostgreSQL sur `stations` et `measurements` (et lecture/écriture dans `predictions`).
2. Connecter `predict_pollution()` (ou l'API FastAPI) pour afficher les prévisions réelles `1h–24h` dans l'onglet `Forecasts & Alerts`.
3. Corriger les ajustements mineurs d'intégration repérés : ajout de `"station_id": "station"` dans `features.py` si besoin, et harmonisation de l'unité `CO` (`mg/m³`) dans `predict.py`.
4. Valider les **7 critères de réussite** du cahier des charges (`AQ-46`) et capturer les écrans finaux.

---

## 8. Critères de réussite du cahier des charges (Tableau de suivi)

| # | Critère de réussite | Statut actuel |
| :-: | :--- | :--- |
| 1 | La plateforme récupère et stocke correctement les données environnementales | **Validé** (`MY1` 2024–2025 + Open-Meteo -> PySpark Parquet/CSV `17 544` lignes ; schéma PostgreSQL prêt) |
| 2 | Les concentrations des principaux polluants sont consultables | **Validé** (`dashboard/app.py` connecté aux données réelles via `data_loader.py`) |
| 3 | Les données peuvent être visualisées sous forme de graphiques et de cartes | **Validé** (Plotly + Folium OpenStreetMap centré sur `MY1`) |
| 4 | Au moins deux modèles prédictifs ont été développés et comparés | **Validé** (4 approches comparées ; 12 modèles `.joblib` exportés) |
| 5 | Le modèle final permet de produire des prédictions sur un horizon défini | **Validé** (`predict_pollution()`, 1h–24h connecté dans `Forecasts & Alerts`) |
| 6 | Les alertes sont déclenchées lorsque les seuils configurés sont dépassés | **Validé** (`detect_current_alerts` + `detect_forecast_alerts`) |
| 7 | Les performances du système sont évaluées et documentées | **Validé** (`test_collection.py` : 6/6 OK ; `test_integration.py` : 2/2 OK ; `evaluate.py` + `PROJECT_TECHNICAL_SPEC.md`) |
