"""AQI classification and threshold-based alert detection (AQ-42 & AQ-44)."""

from __future__ import annotations

import pandas as pd

from components.mock_data import POLLUTANT_UNITS

# Aligned with US-EPA PM2.5 breakpoints used in machine_learning/predict.py
PM25_LEVELS = [
    (12.0, "Good", "green"),
    (35.4, "Moderate", "orange"),
    (55.4, "Unhealthy (Sensitive)", "darkorange"),
    (150.4, "Unhealthy", "red"),
    (250.4, "Very Unhealthy", "purple"),
    (float("inf"), "Hazardous", "darkred"),
]

DEFAULT_THRESHOLDS: dict[str, float] = {
    "pm25": 35.0,
    "pm10": 50.0,
    "no2": 40.0,
    "o3": 100.0,
    "co": 4.0,
    "so2": 20.0,
}


def classify_pm25_aqi(pm25: float) -> tuple[str, str]:
    """Return (AQI category label, Folium color) for a PM2.5 concentration."""
    for limit, label, color in PM25_LEVELS:
        if pm25 <= limit:
            return label, color
    return "Hazardous", "darkred"


def detect_current_alerts(
    measurements_df: pd.DataFrame,
    thresholds: dict[str, float],
) -> pd.DataFrame:
    """Detect threshold exceedances on the latest measurement per station."""
    if measurements_df.empty:
        return pd.DataFrame()

    latest_rows = measurements_df.sort_values("timestamp").groupby("station_id").last().reset_index()
    alerts: list[dict] = []

    for _, row in latest_rows.iterrows():
        for pollutant, limit in thresholds.items():
            if pollutant in row and pd.notna(row[pollutant]) and float(row[pollutant]) > limit:
                val = float(row[pollutant])
                alerts.append(
                    {
                        "source": "Current",
                        "station_id": row["station_id"],
                        "zone_name": row.get("zone_name", row["station_id"]),
                        "pollutant": pollutant.upper(),
                        "value": round(val, 2),
                        "threshold": limit,
                        "unit": POLLUTANT_UNITS.get(pollutant, ""),
                        "timestamp": row["timestamp"],
                        "severity": "High" if val > limit * 1.5 else "Warning",
                    }
                )
    return pd.DataFrame(alerts)


def detect_forecast_alerts(
    predictions_df: pd.DataFrame,
    zone_name: str,
    thresholds: dict[str, float],
) -> pd.DataFrame:
    """Detect threshold exceedances in forecasted pollutant concentrations."""
    if predictions_df.empty:
        return pd.DataFrame()

    pred_map = {"pm25_pred": "pm25", "pm10_pred": "pm10", "no2_pred": "no2"}
    alerts: list[dict] = []

    for _, row in predictions_df.iterrows():
        for col, pollutant in pred_map.items():
            limit = thresholds.get(pollutant)
            if limit is not None and col in row and pd.notna(row[col]) and float(row[col]) > limit:
                val = float(row[col])
                alerts.append(
                    {
                        "source": "Forecast",
                        "station_id": row["station_id"],
                        "zone_name": zone_name,
                        "pollutant": pollutant.upper(),
                        "value": round(val, 2),
                        "threshold": limit,
                        "unit": POLLUTANT_UNITS.get(pollutant, ""),
                        "timestamp": row["target_timestamp"],
                        "severity": "High" if val > limit * 1.5 else "Warning",
                    }
                )
    return pd.DataFrame(alerts)
