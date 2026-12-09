"""Shared data loading + feature engineering for the ML module."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[1]
_CLEAN_CSV = ROOT / "data" / "processed" / "air_quality_clean.csv"
_DATASET_CSV = ROOT / "data" / "processed" / "air_quality_dataset.csv"
DATA_PATH = _CLEAN_CSV if _CLEAN_CSV.exists() else _DATASET_CSV
MODELS_DIR = Path(__file__).resolve().parent / "models"
REPORTS_DIR = Path(__file__).resolve().parent / "reports"

POLLUTANTS = ["pm25", "pm10", "no2", "o3", "co", "so2"]
WEATHER = ["temperature", "humidity", "wind_speed", "wind_direction",
           "pressure", "precipitation"]

# Rename common column variants to the standard names above.
ALIASES = {
    "pm2_5": "pm25", "pm2.5": "pm25", "pm_25": "pm25", "pm25_ugm3_filled": "pm25",
    "pm10_ugm3_filled": "pm10", "no2_ugm3_filled": "no2", "o3_ugm3_filled": "o3",
    "co_ugm3_filled": "co", "so2_ugm3_filled": "so2",
    "nitrogen_dioxide": "no2", "ozone": "o3",
    "carbon_monoxide": "co", "sulphur_dioxide": "so2", "sulfur_dioxide": "so2",
    "temperature_2m": "temperature", "temperature_c": "temperature",
    "relative_humidity_2m": "humidity", "humidity_pct": "humidity",
    "wind_speed_10m": "wind_speed", "wind_speed_ms": "wind_speed",
    "wind_direction_10m": "wind_direction", "wind_direction_deg": "wind_direction",
    "surface_pressure": "pressure", "pressure_hpa": "pressure",
    "precipitation_mm": "precipitation",
    "datetime": "timestamp", "date": "timestamp", "time": "timestamp",
    "city": "station", "location": "station", "station_id": "station",
}

LAGS = [1, 2, 3, 6, 12, 24]


def prepare_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise column names, parse time, enforce a regular hourly grid per station."""
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={k: v for k, v in ALIASES.items() if k in df.columns})
    df = df.loc[:, ~df.columns.duplicated()]
    if "timestamp" not in df.columns:
        raise ValueError("Dataset needs a time column (timestamp/datetime/date/time).")
    if "station" not in df.columns:
        df["station"] = "default"

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True).dt.tz_localize(None)
    df = df.dropna(subset=["timestamp"])
    df = df.drop_duplicates(["station", "timestamp"])

    keep = ["timestamp", "station"] + [c for c in POLLUTANTS + WEATHER if c in df.columns]
    df = df[keep].dropna(axis=1, how="all")

    parts = []
    for st, d in df.groupby("station"):
        d = d.set_index("timestamp").drop(columns="station").sort_index()
        d = d.resample("h").mean()
        d = d.interpolate(limit=3)           # fill short gaps only
        d["station"] = st
        parts.append(d.reset_index())
    return pd.concat(parts, ignore_index=True)


def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Ask P2 for the processed dataset.")
    return prepare_frame(pd.read_csv(path))


def build_features(df: pd.DataFrame, target: str = "pm25", horizon: int = 1,
                   training: bool = True):
    """Return (frame, feature_cols, target_col).

    horizon = number of hours ahead to predict (1..24).
    training=True adds the shifted target and drops incomplete rows.
    training=False keeps every row (used at inference time).
    """
    if target not in df.columns:
        raise ValueError(f"Target '{target}' not in dataset columns: {list(df.columns)}")

    df = df.sort_values(["station", "timestamp"]).reset_index(drop=True)
    g = df.groupby("station", sort=False)
    ts = df["timestamp"]
    new = {}

    # Cyclical time features
    for name, val, period in [("hour", ts.dt.hour, 24),
                              ("dow", ts.dt.day_of_week, 7),
                              ("month", ts.dt.month, 12)]:
        new[f"{name}_sin"] = np.sin(2 * np.pi * val / period)
        new[f"{name}_cos"] = np.cos(2 * np.pi * val / period)
    new["is_weekend"] = (ts.dt.day_of_week >= 5).astype(int)

    pol = [c for c in POLLUTANTS if c in df.columns]
    met = [c for c in WEATHER if c in df.columns]

    # Lagged pollutants / weather
    for c in pol:
        for l in LAGS:
            new[f"{c}_lag{l}"] = g[c].shift(l)
    for c in met:
        for l in (1, 3):
            new[f"{c}_lag{l}"] = g[c].shift(l)

    # Rolling stats + trend of the target
    for w in (6, 24):
        new[f"{target}_roll_mean{w}"] = g[target].transform(lambda s: s.rolling(w, min_periods=w).mean())
        new[f"{target}_roll_std{w}"] = g[target].transform(lambda s: s.rolling(w, min_periods=w).std())
    new[f"{target}_diff1"] = df[target] - g[target].shift(1)

    if "wind_direction" in df.columns:
        rad = np.deg2rad(df["wind_direction"])
        new["wind_dir_sin"], new["wind_dir_cos"] = np.sin(rad), np.cos(rad)

    out = pd.concat([df, pd.DataFrame(new, index=df.index)], axis=1)
    target_col = f"{target}_t+{horizon}"
    feature_cols = [c for c in out.select_dtypes(include=[np.number]).columns]

    if training:
        out[target_col] = g[target].shift(-horizon)
        out = out.dropna(subset=feature_cols + [target_col])
    return out.sort_values("timestamp").reset_index(drop=True), feature_cols, target_col


def time_split(df: pd.DataFrame, test_size: float = 0.2):
    """Chronological split (no shuffling -> no leakage)."""
    df = df.sort_values("timestamp")
    cutoff = df["timestamp"].iloc[int(len(df) * (1 - test_size))]
    return df[df["timestamp"] < cutoff], df[df["timestamp"] >= cutoff], cutoff


def regression_metrics(y_true, y_pred) -> dict:
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "R2": float(r2_score(y_true, y_pred)),
    }