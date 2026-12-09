"""Mock data generator aligned with London MY1 (UK-AIR) and Open-Meteo schemas."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd


STATIONS = [
    {
        "station_id": "MY1",
        "zone_name": "London — Marylebone Road",
        "latitude": 51.522530,
        "longitude": -0.154611,
    },
]

POLLUTANT_UNITS = {
    "pm25": "µg/m³",
    "pm10": "µg/m³",
    "no2": "µg/m³",
    "o3": "µg/m³",
    "co": "mg/m³",
    "so2": "µg/m³",
}


def get_mock_stations() -> pd.DataFrame:
    """Return monitoring station metadata with coordinates."""
    return pd.DataFrame(STATIONS)


def get_mock_measurements(hours: int = 336) -> pd.DataFrame:
    """Generate synthetic hourly pollutant and weather measurements for MY1."""
    rng = np.random.default_rng(42)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    timestamps = [now - timedelta(hours=i) for i in range(hours)][::-1]

    rows: list[dict] = []
    for station in STATIONS:
        for ts in timestamps:
            rush_hour = 10.0 if ts.hour in (7, 8, 9, 17, 18, 19, 20) else 0.0
            weekend_factor = 0.8 if ts.weekday() >= 5 else 1.0
            pm25 = max(4.0, (18.0 + rush_hour) * weekend_factor + rng.normal(0, 5.5))
            pm10 = max(8.0, pm25 * 1.65 + rng.normal(0, 6.0))
            no2 = max(8.0, (28.0 + rush_hour * 1.8) * weekend_factor + rng.normal(0, 6.0))
            o3 = max(10.0, 42.0 + (14.0 if 12 <= ts.hour <= 16 else 0.0) + rng.normal(0, 5.5))
            co = max(0.1, (0.45 + rush_hour * 0.03) * weekend_factor + rng.normal(0, 0.08))
            so2 = max(1.0, 4.5 + rng.normal(0, 1.5))

            temp = 11.0 + 4.5 * np.sin((ts.hour - 6) / 24 * 2 * np.pi) + rng.normal(0, 1.0)
            humidity = np.clip(74.0 - 10.0 * np.sin((ts.hour - 6) / 24 * 2 * np.pi) + rng.normal(0, 5.0), 30.0, 98.0)
            wind_speed = max(0.3, 4.2 + rng.normal(0, 1.5))
            wind_dir = (220.0 + rng.normal(0, 40.0)) % 360.0
            pressure = 1014.0 + rng.normal(0, 5.0)
            precip = max(0.0, float(rng.exponential(0.4)) if rng.random() < 0.15 else 0.0)

            rows.append(
                {
                    "station_id": station["station_id"],
                    "zone_name": station["zone_name"],
                    "timestamp": ts,
                    "pm25": round(float(pm25), 2),
                    "pm10": round(float(pm10), 2),
                    "no2": round(float(no2), 2),
                    "o3": round(float(o3), 2),
                    "co": round(float(co), 3),
                    "so2": round(float(so2), 2),
                    "temperature": round(float(temp), 1),
                    "humidity": round(float(humidity), 1),
                    "wind_speed": round(float(wind_speed), 1),
                    "wind_direction": round(float(wind_dir), 0),
                    "pressure": round(float(pressure), 1),
                    "precipitation": round(float(precip), 2),
                }
            )
    return pd.DataFrame(rows)


def get_mock_predictions(station_id: str, horizon_hours: int = 24) -> pd.DataFrame:
    """Generate synthetic hourly pollution forecasts for the next horizon_hours."""
    rng = np.random.default_rng(7)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    rows: list[dict] = []
    for h in range(1, horizon_hours + 1):
        ts = now + timedelta(hours=h)
        rush = 11.0 if ts.hour in (7, 8, 9, 17, 18, 19, 20) else 0.0
        pm25_pred = max(5.0, 21.0 + rush + rng.normal(0, 4.0))
        pm10_pred = max(10.0, pm25_pred * 1.65 + rng.normal(0, 4.5))
        no2_pred = max(8.0, 30.0 + rush * 1.6 + rng.normal(0, 4.0))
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
