"""Mock data generator for dashboard development prior to DB/ML integration."""

from __future__ import annotations

from datetime import datetime, timedelta
import numpy as np
import pandas as pd


STATIONS = [
    {"station_id": "ST-01", "zone_name": "Centre-Ville", "latitude": 31.6295, "longitude": -7.9811},
    {"station_id": "ST-02", "zone_name": "Zone Industrielle", "latitude": 31.6480, "longitude": -8.0150},
    {"station_id": "ST-03", "zone_name": "Quartier Universitaire", "latitude": 31.6495, "longitude": -7.9920},
    {"station_id": "ST-04", "zone_name": "Périphérie Nord", "latitude": 31.6710, "longitude": -7.9700},
]


def get_mock_stations() -> pd.DataFrame:
    """Return sample monitoring stations with coordinates."""
    return pd.DataFrame(STATIONS)


def get_mock_measurements(hours: int = 72) -> pd.DataFrame:
    """Generate synthetic hourly pollutant and weather measurements."""
    rng = np.random.default_rng(42)
    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    timestamps = [now - timedelta(hours=i) for i in range(hours)][::-1]

    rows: list[dict] = []
    for idx, station in enumerate(STATIONS):
        base_pm25 = 18.0 + idx * 8.0
        for ts in timestamps:
            rush_hour = 8.0 if ts.hour in (8, 9, 18, 19, 20) else 0.0
            pm25 = max(4.0, base_pm25 + rush_hour + rng.normal(0, 4.5))
            pm10 = max(8.0, pm25 * 1.7 + rng.normal(0, 5.0))
            no2 = max(5.0, 22.0 + rush_hour * 1.5 + idx * 5.0 + rng.normal(0, 4.0))
            o3 = max(10.0, 45.0 + (10.0 if 12 <= ts.hour <= 16 else 0.0) + rng.normal(0, 5.0))
            co = max(0.1, 0.5 + rush_hour * 0.05 + rng.normal(0, 0.1))
            rows.append(
                {
                    "station_id": station["station_id"],
                    "zone_name": station["zone_name"],
                    "timestamp": ts,
                    "pm25": round(float(pm25), 2),
                    "pm10": round(float(pm10), 2),
                    "no2": round(float(no2), 2),
                    "o3": round(float(o3), 2),
                    "co": round(float(co), 2),
                    "temperature": round(float(20.0 + 6.0 * np.sin(ts.hour / 24 * 2 * np.pi) + rng.normal(0, 0.8)), 1),
                    "humidity": round(float(55.0 + rng.normal(0, 6.0)), 1),
                }
            )
    return pd.DataFrame(rows)


def get_mock_predictions(station_id: str, horizon_hours: int = 24) -> pd.DataFrame:
    """Generate synthetic hourly pollution forecasts for the next horizon_hours."""
    rng = np.random.default_rng(7)
    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    rows: list[dict] = []
    for h in range(1, horizon_hours + 1):
        ts = now + timedelta(hours=h)
        rush = 7.0 if ts.hour in (8, 9, 18, 19, 20) else 0.0
        pm25_pred = max(5.0, 24.0 + rush + rng.normal(0, 3.0))
        pm10_pred = max(10.0, pm25_pred * 1.65 + rng.normal(0, 4.0))
        no2_pred = max(6.0, 26.0 + rush * 1.3 + rng.normal(0, 3.5))
        rows.append(
            {
                "station_id": station_id,
                "target_timestamp": ts,
                "pm25_pred": round(float(pm25_pred), 2),
                "pm10_pred": round(float(pm10_pred), 2),
                "no2_pred": round(float(no2_pred), 2),
            }
        )
    return pd.DataFrame(rows)
