"""Unified data & ML prediction loader for the Streamlit dashboard (AQ-45)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from components.mock_data import (
    get_mock_measurements,
    get_mock_predictions,
    get_mock_stations,
)

PARQUET_PATH = PROJECT_ROOT / "data" / "processed" / "air_quality_dataset.parquet"
CSV_PATH = PROJECT_ROOT / "data" / "processed" / "air_quality_dataset.csv"
MODELS_DIR = PROJECT_ROOT / "machine_learning" / "models"

STATION_FALLBACK = {
    "station_id": "MY1",
    "zone_name": "London — Marylebone Road",
    "latitude": 51.522530,
    "longitude": -0.154611,
}


def _normalize_processed_frame(df: pd.DataFrame, stations_df: pd.DataFrame) -> pd.DataFrame:
    """Map Mouatassem's processed schema to the dashboard's standard columns."""
    out = pd.DataFrame()
    out["timestamp"] = pd.to_datetime(df["timestamp"], utc=True).dt.tz_localize(None)
    out["station_id"] = df["station_id"].values if "station_id" in df.columns else "MY1"
    zone_map = dict(zip(stations_df["station_id"], stations_df["zone_name"]))
    out["zone_name"] = out["station_id"].map(zone_map).fillna("London — Marylebone Road")

    for pol in ("pm25", "pm10", "no2", "o3", "so2"):
        col = f"{pol}_ugm3_filled" if f"{pol}_ugm3_filled" in df.columns else pol
        if col in df.columns:
            out[pol] = pd.to_numeric(df[col], errors="coerce")

    # CO is stored in ug/m3 in the processed dataset; convert back to mg/m3 for dashboard display/thresholds.
    if "co_ugm3_filled" in df.columns:
        out["co"] = pd.to_numeric(df["co_ugm3_filled"], errors="coerce") / 1000.0
    elif "co" in df.columns:
        out["co"] = pd.to_numeric(df["co"], errors="coerce")

    weather_map = {
        "temperature_c": "temperature",
        "humidity_pct": "humidity",
        "wind_speed_ms": "wind_speed",
        "wind_direction_deg": "wind_direction",
        "pressure_hpa": "pressure",
        "precipitation_mm": "precipitation",
    }
    for src, dst in weather_map.items():
        if src in df.columns:
            out[dst] = pd.to_numeric(df[src], errors="coerce")
        elif dst in df.columns:
            out[dst] = pd.to_numeric(df[dst], errors="coerce")

    return out.sort_values("timestamp").reset_index(drop=True)


def load_stations_and_measurements(tail_hours: int = 720) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Load stations & measurements from PostgreSQL, processed Parquet/CSV, or mock fallback."""
    if os.environ.get("DB_PASSWORD"):
        try:
            from big_data.database import get_connection

            conn = get_connection()
            try:
                st_df = pd.read_sql(
                    "SELECT station_id, name AS zone_name, latitude, longitude FROM stations",
                    conn,
                )
                meas_df = pd.read_sql(
                    """
                    SELECT * FROM (
                        SELECT * FROM air_quality_hourly
                        ORDER BY timestamp DESC
                        LIMIT %s
                    ) sub
                    ORDER BY timestamp ASC
                    """,
                    conn,
                    params=(tail_hours,),
                )
                if not st_df.empty and not meas_df.empty:
                    return st_df, _normalize_processed_frame(meas_df, st_df), "PostgreSQL (live)"
            finally:
                conn.close()
        except Exception:
            pass

    if PARQUET_PATH.exists() or CSV_PATH.exists():
        st_df = pd.DataFrame([STATION_FALLBACK])
        raw_df = pd.read_parquet(PARQUET_PATH) if PARQUET_PATH.exists() else pd.read_csv(CSV_PATH)
        norm_df = _normalize_processed_frame(raw_df.tail(tail_hours), st_df)
        label = "PySpark Parquet Dataset" if PARQUET_PATH.exists() else "Processed CSV Dataset"
        return st_df, norm_df, label

    return get_mock_stations(), get_mock_measurements(hours=min(tail_hours, 336)), "Mock Data"


def load_ml_predictions(
    zone_df: pd.DataFrame,
    station_id: str,
    horizon_hours: int = 24,
) -> tuple[pd.DataFrame, str, dict]:
    """Generate forecasts using trained ML models in machine_learning/models/ when available."""
    available_models = list(MODELS_DIR.glob("best_model_*_h*.joblib"))
    if not available_models or len(zone_df) < 36:
        return get_mock_predictions(station_id=station_id, horizon_hours=horizon_hours), "Mock Forecast", {}

    from machine_learning.predict import predict_pollution

    # Prepare history in ML units (CO in ug/m3 if trained on processed dataset)
    hist = zone_df.tail(72).copy()
    if "co" in hist.columns:
        hist["co"] = hist["co"] * 1000.0
    hist = hist.drop(columns=["station_id"], errors="ignore")
    hist["station"] = station_id

    # Use available trained horizons up to horizon_hours
    rows_by_ts: dict[str, dict] = {}
    model_info: dict = {}

    for target in ("pm25", "pm10", "no2"):
        trained_h = sorted(
            int(p.stem.split("_h")[-1])
            for p in MODELS_DIR.glob(f"best_model_{target}_h*.joblib")
        )
        horizons = [h for h in trained_h if h <= horizon_hours] or (trained_h[:1] if trained_h else [])
        for h in horizons:
            try:
                res = predict_pollution(hist, horizon=h, target=target)
                ts_key = res["forecast_for"]
                entry = rows_by_ts.setdefault(
                    ts_key,
                    {"station_id": station_id, "target_timestamp": pd.to_datetime(ts_key)},
                )
                entry[f"{target}_pred"] = res["prediction"]
                model_info[f"{target}_h{h}"] = f"{res['model']} (R²={res['model_metrics'].get('R2', 'N/A')})"
            except Exception:
                continue

    if not rows_by_ts:
        return get_mock_predictions(station_id=station_id, horizon_hours=horizon_hours), "Mock Forecast", {}

    pred_df = pd.DataFrame(rows_by_ts.values()).sort_values("target_timestamp").reset_index(drop=True)
    for col in ("pm25_pred", "pm10_pred", "no2_pred"):
        if col not in pred_df.columns:
            pred_df[col] = None
    return pred_df, "Trained ML Models", model_info
