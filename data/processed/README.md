# Dataset qualité de l'air, Londres Marylebone Road (MY1)

Dataset horaire propre, fusionnant mesures de pollution et météo, produit par
le pipeline Big Data (Personne 2). Fichiers : `air_quality_dataset.csv`,
`air_quality_dataset.parquet` et la table PostgreSQL `air_quality_hourly`.

## Sources

- Pollution : UK-AIR / Defra, station MY1 (Marylebone Road, station de bord de route).
- Météo : Open-Meteo Historical Weather API. Ce sont des données de modèle sur grille
  (réanalyse), et non des mesures d'un capteur situé à la station.

## Couverture

- Période : 2024-01-01 01:00 UTC à 2026-01-01 00:00 UTC.
- 17 544 lignes, une par heure, sans heure manquante ni doublon. 45 colonnes.
- Une seule station : le dataset ne contient aucune dimension spatiale.

## Conventions

- Tous les horodatages sont en UTC (format `YYYY-MM-DDTHH:MM:SSZ` dans le CSV).
- Pollution : l'horodatage désigne la FIN de l'heure moyennée
  (la ligne `01:00` correspond à la moyenne de 00:00 à 01:00).
- Météo : jointure directe sur l'horodatage UTC. Les variables instantanées sont
  prises à l'heure indiquée.
- Précipitations : convention de l'API à confirmer (voir Limites).
- Toutes les concentrations sont en µg/m³. Le CO, fourni en mg/m³, est converti (x 1000).

## Colonnes

Pour chaque polluant `p` parmi `co`, `pm10`, `no2`, `o3`, `pm25`, `so2` :

| Colonne | Description |
|---|---|
| `p_ugm3` | Concentration nettoyée en µg/m³. NaN si manquante, invalide ou négative. |
| `p_ugm3_filled` | Même série, avec les trous de 3 h au plus comblés par interpolation linéaire. |
| `p_ugm3_imputed` | Booléen : True si la valeur de `p_ugm3_filled` a été reconstituée. |
| `p_quality_flag` | Résultat du nettoyage : `valid`, `missing`, `negative_invalid` ou `invalid_numeric`. Calculé sur la valeur brute, avant interpolation. |
| `p_status` | Statut de validation fourni par UK-AIR, conservé tel quel. |
| `p_unit` | Unité d'origine du fournisseur (par exemple `mgm-3` pour le CO). Information de traçabilité : les valeurs de `p_ugm3` sont déjà converties. |

Météo :

| Colonne | Unité | Description |
|---|---|---|
| `temperature_c` | °C | Température à 2 m |
| `humidity_pct` | % | Humidité relative à 2 m |
| `wind_speed_ms` | m/s | Vitesse du vent à 10 m |
| `wind_direction_deg` | ° | Direction du vent à 10 m (0 à 360) |
| `wind_dir_sin`, `wind_dir_cos` | sans unité | Encodage circulaire de la direction du vent |
| `pressure_hpa` | hPa | Pression de surface |
| `precipitation_mm` | mm | Précipitations horaires |

## Valeurs manquantes

- Les trous de 3 heures consécutives au plus sont interpolés linéairement
  (colonnes `_filled`). Valeurs reconstituées : CO 85, PM10 103, NO2 80, O3 111,
  PM2.5 221, SO2 147.
- Au-delà de 3 h, les NaN sont conservés. Il reste dans `_filled` : CO 1 681
  (9,6 %), PM10 984, NO2 587, O3 594, PM2.5 602, SO2 349.
- Les colonnes `_ugm3` ne sont jamais modifiées par l'interpolation.
- Le seuil de 3 h a été choisi car les seuils supérieurs récupèrent très peu de
  valeurs supplémentaires et risquent de lisser les cycles diurnes (notamment O3).

## Valeurs aberrantes

Détectées par la méthode IQR (facteur 1,5) et analysées, mais non supprimées :
les pics peuvent correspondre à de vrais épisodes de pollution.

## Recommandations pour la modélisation

- Utiliser `_ugm3_filled` pour les modèles, ou `_ugm3` pour travailler sans aucune reconstitution.
- Les NaN restants doivent être traités par le modèle ou par suppression de lignes
  (XGBoost les accepte nativement).
- Séparer train et test chronologiquement.
- L'interpolation linéaire utilise la valeur qui suit un trou : elle concerne peu de
  lignes, mais il faut en avoir conscience pour les cibles de prédiction proches de la
  frontière train/test. En cas de doute, utiliser `_ugm3` pour la cible.

## Limites

- Une seule station : pas de comparaison entre zones.
- La dernière ligne (2026-01-01 00:00 UTC) n'a pas de données météo.
- La météo provient d'une grille de modèle, pas de la station.
- Convention de précipitations Open-Meteo à confirmer dans la documentation.

## Reproduction

Pipeline : `scripts/run_spark_pipeline.py` (Spark), vérifié contre Pandas par
`scripts/compare_spark_pandas.py` et `scripts/compare_spark_filled.py`.
Base de données : `scripts/load_database.py` puis `scripts/verify_database.py`
(variables d'environnement `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`).
La table PostgreSQL ne contient pas les colonnes `_unit`.