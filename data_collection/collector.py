"""Automated data collection pipeline (Personne 1 — Elmahdi)."""

from air_quality_api import download_pollution_data
from weather_api import download_weather_data


def collect_historical_data():
    for year in (2024, 2025):
        print(f"\n--- Collecting data for {year} ---")
        download_pollution_data(year)
        download_weather_data(year)

    print("\nHistorical collection completed.")


if __name__ == "__main__":
    collect_historical_data()
    