"""Streamlit dashboard for Urban Air Quality Monitoring & Prediction (Member 4 — Ayoub)."""

from __future__ import annotations

from datetime import timedelta
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from components.charts import (
    build_forecast_chart,
    build_hourly_peak_chart,
    build_temporal_chart,
    build_weather_correlation_chart,
)
from components.map_view import build_pollution_map
from components.metrics import (
    DEFAULT_THRESHOLDS,
    classify_pm25_aqi,
    detect_current_alerts,
    detect_forecast_alerts,
)
from components.data_loader import (
    load_ml_predictions,
    load_stations_and_measurements,
)
from components.mock_data import POLLUTANT_UNITS

st.set_page_config(page_title="Urban Air Quality Monitor", layout="wide")
st.title("Urban Air Quality Monitoring & Prediction")

stations_df, measurements_df, data_source_label = load_stations_and_measurements(tail_hours=720)
st.caption(f"London Marylebone Road (MY1) — Data source: **{data_source_label}**")

with st.sidebar:
    st.header("Controls")
    selected_zone = st.selectbox("Monitoring Zone", stations_df["zone_name"].tolist())
    selected_pollutant = st.selectbox(
        "Pollutant",
        list(POLLUTANT_UNITS.keys()),
        format_func=lambda p: f"{p.upper()} ({POLLUTANT_UNITS[p]})",
    )
    window_hours = st.selectbox("Time Window", [24, 72, 168, 336], index=1, format_func=lambda h: f"Last {h}h")
    horizon_hours = st.slider("Forecast Horizon (hours)", min_value=1, max_value=24, value=12)

    st.divider()
    st.subheader("Alert Thresholds")
    thresholds = {
        "pm25": st.number_input("PM2.5 (µg/m³)", min_value=1.0, value=DEFAULT_THRESHOLDS["pm25"], step=1.0),
        "pm10": st.number_input("PM10 (µg/m³)", min_value=1.0, value=DEFAULT_THRESHOLDS["pm10"], step=1.0),
        "no2": st.number_input("NO2 (µg/m³)", min_value=1.0, value=DEFAULT_THRESHOLDS["no2"], step=1.0),
        "o3": st.number_input("O3 (µg/m³)", min_value=1.0, value=DEFAULT_THRESHOLDS["o3"], step=5.0),
        "co": st.number_input("CO (mg/m³)", min_value=0.1, value=DEFAULT_THRESHOLDS["co"], step=0.5),
        "so2": st.number_input("SO2 (µg/m³)", min_value=1.0, value=DEFAULT_THRESHOLDS["so2"], step=1.0),
    }

station_row = stations_df[stations_df["zone_name"] == selected_zone].iloc[0]
station_id = station_row["station_id"]

zone_all_df = measurements_df[measurements_df["station_id"] == station_id].sort_values("timestamp")
cutoff_ts = zone_all_df["timestamp"].max() - timedelta(hours=window_hours)
zone_df = zone_all_df[zone_all_df["timestamp"] >= cutoff_ts]
latest = zone_all_df.iloc[-1]

pred_df, forecast_source_label, model_info = load_ml_predictions(
    zone_all_df, station_id=station_id, horizon_hours=horizon_hours
)
current_alerts_df = detect_current_alerts(measurements_df[measurements_df["station_id"] == station_id], thresholds)
forecast_alerts_df = detect_forecast_alerts(pred_df, selected_zone, thresholds)
all_alerts_df = pd.concat([current_alerts_df, forecast_alerts_df], ignore_index=True)

# KPI Summary Row
pm25_val = float(latest["pm25"]) if pd.notna(latest.get("pm25")) else 0.0
aqi_label, _ = classify_pm25_aqi(pm25_val)
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("AQI Status", aqi_label)
k2.metric("PM2.5 (µg/m³)", f"{latest['pm25']:.1f}" if pd.notna(latest.get("pm25")) else "N/A")
k3.metric("PM10 (µg/m³)", f"{latest['pm10']:.1f}" if pd.notna(latest.get("pm10")) else "N/A")
k4.metric("NO2 (µg/m³)", f"{latest['no2']:.1f}" if pd.notna(latest.get("no2")) else "N/A")
k5.metric("O3 (µg/m³)", f"{latest['o3']:.1f}" if pd.notna(latest.get("o3")) else "N/A")
k6.metric("Temp (°C)", f"{latest['temperature']:.1f}" if pd.notna(latest.get("temperature")) else "N/A")

# Alert Banner (AQ-44)
if not current_alerts_df.empty:
    summary = " | ".join(
        f"{r['pollutant']} ({r['value']} > {r['threshold']} {r['unit']})"
        for _, r in current_alerts_df.iterrows()
    )
    st.error(f"Active Threshold Alert in **{selected_zone}** at {latest['timestamp']}: {summary}")
else:
    st.success(f"No current threshold exceedances in {selected_zone} (latest: {latest['timestamp']}).")

# Main Dashboard Tabs
tab_overview, tab_analysis, tab_forecast = st.tabs(
    ["Monitoring & Map", "Peak Hours & Weather", "Forecasts & Alerts"]
)

with tab_overview:
    left_col, right_col = st.columns([3, 2])
    with left_col:
        fig_temp = build_temporal_chart(
            zone_df,
            pollutant=selected_pollutant,
            zone_name=selected_zone,
            threshold=thresholds.get(selected_pollutant),
        )
        st.plotly_chart(fig_temp, use_container_width=True)
    with right_col:
        st.subheader("Station Map")
        fmap = build_pollution_map(stations_df, measurements_df)
        st_folium(fmap, width=None, height=400)

with tab_analysis:
    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(build_hourly_peak_chart(zone_df, selected_pollutant), use_container_width=True)
    with col_b:
        weather_var = st.selectbox(
            "Weather Variable",
            ["temperature", "humidity", "wind_speed", "pressure", "precipitation"],
            format_func=lambda w: w.replace("_", " ").title(),
        )
        st.plotly_chart(
            build_weather_correlation_chart(zone_df, selected_pollutant, weather_var),
            use_container_width=True,
        )

with tab_forecast:
    st.caption(f"Forecast source: **{forecast_source_label}**")
    if model_info:
        st.caption("Active models: " + " | ".join(f"`{k}`: {v}" for k, v in model_info.items()))
    st.plotly_chart(build_forecast_chart(pred_df, selected_zone, thresholds), use_container_width=True)
    st.subheader("Detected Alerts (Current + Forecast)")
    if all_alerts_df.empty:
        st.info("No current or forecasted threshold exceedances for the selected thresholds.")
    else:
        st.dataframe(all_alerts_df, use_container_width=True, hide_index=True)
