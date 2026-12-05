# Data Directory

- `raw/`: Raw environmental and meteorological data collected by `data_collection/collector.py` (CSV/JSON). Ignored by Git.
- `processed/`: Cleaned, merged, and aggregated datasets produced by `big_data/spark_pipeline.py` for PostgreSQL ingestion and ML training. Ignored by Git.
