"""Streamlit dashboard for Urban Air Quality Monitoring & Prediction (Member 4)."""

from __future__ import annotations

import folium
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from components.mock_data import (
    get_mock_measurements,
    get_mock_predictions,
    get_mock_stations,
)

THRESHOLDS = {
    "pm25": 35.0,
    "pm10": 50.0,
    "no2": 40.0,
}


def compute_simple_aqi(pm25: float, pm10: float) -> tuple[str, str]:
    """Return a simplified AQI category and color based on PM2.5/PM10."""
    if pm25 <= 12 and pm10 <= 25:
        return "Good", "green"
    if pm25 <= 35 and pm10 <= 50:
        return "Moderate", "orange"
    return "Unhealthy", "red"


st.set_page_config(page_title="Urban Air Quality Monitor", layout="wide")
st.title("Urban Air Quality Monitoring & Prediction")
st.caption("Starter dashboard running on mock data — ready for PostgreSQL & ML integration.")

stations_df = get_mock_stations()
measurements_df = get_mock_measurements(hours=72)

with st.sidebar:
    st.header("Filters")
    selected_zone = st.selectbox("Zone", stations_df["zone_name"].tolist())
    selected_pollutant = st.selectbox("Pollutant", ["pm25", "pm10", "no2", "o3", "co"])
    horizon_hours = st.slider("Forecast Horizon (hours)", min_value=1, max_value=24, value=12)

station_row = stations_df[stations_df["zone_name"] == selected_zone].iloc[0]
station_id = station_row["station_id"]
zone_df = measurements_df[measurements_df["station_id"] == station_id].sort_values("timestamp")
latest = zone_df.iloc[-1]

aqi_label, _ = compute_simple_aqi(latest["pm25"], latest["pm10"])

# KPI Row
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("AQI Status", aqi_label)
col2.metric("PM2.5 (µg/m³)", f"{latest['pm25']:.1f}")
col3.metric("PM10 (µg/m³)", f"{latest['pm10']:.1f}")
col4.metric("NO2 (µg/m³)", f"{latest['no2']:.1f}")
col5.metric("Temp (°C)", f"{latest['temperature']:.1f}")

# Threshold Alerts
alerts = [
    f"{poll.upper()} exceeded threshold ({latest[poll]:.1f} > {limit})"
    for poll, limit in THRESHOLDS.items()
    if latest[poll] > limit
]
if alerts:
    st.error(f"Alert in **{selected_zone}** at {latest['timestamp']}: " + " | ".join(alerts))
else:
    st.success(f"No threshold exceedances currently detected in {selected_zone}.")

# Temporal Chart + Map
left_col, right_col = st.columns([3, 2])

with left_col:
    st.subheader(f"{selected_pollutant.upper()} Temporal Evolution — {selected_zone}")
    fig = px.line(
        zone_df,
        x="timestamp",
        y=selected_pollutant,
        markers=True,
        labels={"timestamp": "Time (UTC)", selected_pollutant: selected_pollutant.upper()},
    )
    st.plotly_chart(fig, use_container_width=True)

with right_col:
    st.subheader("Monitoring Zones Map")
    latest_all = measurements_df.sort_values("timestamp").groupby("station_id").last().reset_index()
    map_df = stations_df.merge(latest_all, on=["station_id", "zone_name"])
    m = folium.Map(location=[map_df["latitude"].mean(), map_df["longitude"].mean()], zoom_start=12)
    for _, row in map_df.iterrows():
        _, color = compute_simple_aqi(row["pm25"], row["pm10"])
        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=10,
            color=color,
            fill=True,
            fill_opacity=0.7,
            tooltip=f"{row['zone_name']} | PM2.5: {row['pm25']} | PM10: {row['pm10']} | NO2: {row['no2']}",
        ).add_to(m)
    st_folium(m, width=None, height=380)

# ML Predictions Section
st.subheader(f"Forecast ({horizon_hours}h Horizon) — {selected_zone}")
pred_df = get_mock_predictions(station_id=station_id, horizon_hours=horizon_hours)
pred_fig = px.line(
    pred_df,
    x="target_timestamp",
    y=["pm25_pred", "pm10_pred", "no2_pred"],
    labels={"target_timestamp": "Target Time (UTC)", "value": "Predicted Concentration (µg/m³)"},
)
st.plotly_chart(pred_fig, use_container_width=True)
