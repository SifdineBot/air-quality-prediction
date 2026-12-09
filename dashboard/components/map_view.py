"""Interactive Folium map component for monitoring stations (AQ-43)."""

from __future__ import annotations

import folium
import pandas as pd

from components.metrics import classify_pm25_aqi


def build_pollution_map(stations_df: pd.DataFrame, measurements_df: pd.DataFrame) -> folium.Map:
    """Render a Folium map with color-coded station markers and pollutant tooltips."""
    latest = measurements_df.sort_values("timestamp").groupby("station_id").last().reset_index()
    map_df = stations_df.merge(latest, on=["station_id", "zone_name"], how="left")

    center_lat = float(map_df["latitude"].mean())
    center_lon = float(map_df["longitude"].mean())
    fmap = folium.Map(location=[center_lat, center_lon], zoom_start=13, tiles="CartoDB positron")

    for _, row in map_df.iterrows():
        pm25 = float(row.get("pm25", 0.0) or 0.0)
        aqi_label, color = classify_pm25_aqi(pm25)
        tooltip_html = (
            f"<b>{row['zone_name']} ({row['station_id']})</b><br>"
            f"AQI Status: <b>{aqi_label}</b><br>"
            f"PM2.5: {row.get('pm25', 'N/A')} µg/m³<br>"
            f"PM10: {row.get('pm10', 'N/A')} µg/m³<br>"
            f"NO2: {row.get('no2', 'N/A')} µg/m³<br>"
            f"O3: {row.get('o3', 'N/A')} µg/m³ | CO: {row.get('co', 'N/A')} mg/m³"
        )
        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=14,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.75,
            tooltip=folium.Tooltip(tooltip_html),
        ).add_to(fmap)

    return fmap
