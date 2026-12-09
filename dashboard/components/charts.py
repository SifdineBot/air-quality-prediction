"""Plotly visualizations for temporal evolution, peak hours, and weather correlation (AQ-42)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from components.mock_data import POLLUTANT_UNITS


def build_temporal_chart(
    df: pd.DataFrame,
    pollutant: str,
    zone_name: str,
    threshold: float | None = None,
) -> go.Figure:
    """Line chart of pollutant concentration over time with an optional threshold line."""
    unit = POLLUTANT_UNITS.get(pollutant, "")
    fig = px.line(
        df,
        x="timestamp",
        y=pollutant,
        markers=True,
        title=f"{pollutant.upper()} Evolution — {zone_name}",
        labels={"timestamp": "Time (UTC)", pollutant: f"{pollutant.upper()} ({unit})"},
    )
    if threshold is not None:
        fig.add_hline(
            y=threshold,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Alert Threshold ({threshold} {unit})",
            annotation_position="top left",
        )
    fig.update_layout(hovermode="x unified", margin=dict(l=20, r=20, t=45, b=20))
    return fig


def build_hourly_peak_chart(df: pd.DataFrame, pollutant: str) -> go.Figure:
    """Bar chart showing average pollutant concentration by hour of day."""
    unit = POLLUTANT_UNITS.get(pollutant, "")
    hourly = (
        df.assign(hour=pd.to_datetime(df["timestamp"]).dt.hour)
        .groupby("hour", as_index=False)[pollutant]
        .mean()
    )
    fig = px.bar(
        hourly,
        x="hour",
        y=pollutant,
        title=f"Average {pollutant.upper()} by Hour of Day (Peak Periods)",
        labels={"hour": "Hour (UTC)", pollutant: f"Avg {pollutant.upper()} ({unit})"},
        color=pollutant,
        color_continuous_scale="YlOrRd",
    )
    fig.update_layout(xaxis=dict(dtick=2), margin=dict(l=20, r=20, t=45, b=20))
    return fig


def build_weather_correlation_chart(
    df: pd.DataFrame,
    pollutant: str,
    weather_var: str,
) -> go.Figure:
    """Scatter plot comparing a pollutant against a meteorological variable."""
    unit = POLLUTANT_UNITS.get(pollutant, "")
    fig = px.scatter(
        df,
        x=weather_var,
        y=pollutant,
        title=f"{pollutant.upper()} vs {weather_var.replace('_', ' ').title()}",
        labels={
            weather_var: weather_var.replace("_", " ").title(),
            pollutant: f"{pollutant.upper()} ({unit})",
        },
        opacity=0.65,
    )
    fig.update_layout(margin=dict(l=20, r=20, t=45, b=20))
    return fig


def build_forecast_chart(
    pred_df: pd.DataFrame,
    zone_name: str,
    thresholds: dict[str, float],
) -> go.Figure:
    """Line chart of 1h–24h forecasted pollutant levels."""
    fig = px.line(
        pred_df,
        x="target_timestamp",
        y=["pm25_pred", "pm10_pred", "no2_pred"],
        markers=True,
        title=f"Pollution Forecast — {zone_name}",
        labels={"target_timestamp": "Target Time (UTC)", "value": "Predicted (µg/m³)", "variable": "Pollutant"},
    )
    if "pm25" in thresholds:
        fig.add_hline(
            y=thresholds["pm25"],
            line_dash="dot",
            line_color="red",
            annotation_text=f"PM2.5 Limit ({thresholds['pm25']})",
        )
    fig.update_layout(hovermode="x unified", margin=dict(l=20, r=20, t=45, b=20))
    return fig
