import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from big_data.preprocessing import (
    load_ukair_data,
    normalize_timestamps,
    clean_pollutant_values,
    convert_pollutant_units,
    load_weather_data,
    merge_pollution_weather,
)


def prepare_pollution(year):
    df = load_ukair_data(year)
    df = normalize_timestamps(df)
    df = clean_pollutant_values(df)
    df = convert_pollutant_units(df)
    return df


def main():
    pollution = pd.concat(
        [prepare_pollution(y) for y in (2024, 2025)], ignore_index=True
    )
    weather = pd.concat(
        [load_weather_data(y) for y in (2024, 2025)], ignore_index=True
    )

    print(f"Pollution : {len(pollution)} lignes, "
          f"{pollution['timestamp'].min()} -> {pollution['timestamp'].max()}")
    print(f"Météo     : {len(weather)} lignes, "
          f"{weather['timestamp'].min()} -> {weather['timestamp'].max()}")

    print(f"Doublons pollution : {pollution['timestamp'].duplicated().sum()}")
    print(f"Doublons météo     : {weather['timestamp'].duplicated().sum()}")

    merged = merge_pollution_weather(pollution, weather)

    weather_cols = [c for c in weather.columns if c != "timestamp"]
    print(f"\nFusion : {len(merged)} lignes")
    print("NaN météo après fusion :")
    print(merged[weather_cols].isna().sum())

    no_weather = merged[merged[weather_cols].isna().all(axis=1)]
    print(f"\nHeures sans aucune météo : {len(no_weather)}")
    if len(no_weather):
        print(no_weather["timestamp"].tolist())


if __name__ == "__main__":
    main()