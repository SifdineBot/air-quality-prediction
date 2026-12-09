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
    add_wind_components,
    fill_short_gaps,
)

POLLUTANT_COLS = [f"{p}_ugm3" for p in ("co", "pm10", "no2", "o3", "pm25", "so2")]


def prepare_pollution(year):
    df = load_ukair_data(year)
    df = normalize_timestamps(df)
    df = clean_pollutant_values(df)
    return convert_pollutant_units(df)


def main():
    pollution = pd.concat(
        [prepare_pollution(y) for y in (2024, 2025)], ignore_index=True
    )
    weather = pd.concat(
        [load_weather_data(y) for y in (2024, 2025)], ignore_index=True
    )

    merged = merge_pollution_weather(pollution, weather)
    merged = add_wind_components(merged)

    print("NaN avant traitement :")
    print(merged[POLLUTANT_COLS].isna().sum())

    print("\nValeurs reconstituées selon le seuil max_gap :")
    rows = []
    for max_gap in (1, 3, 6, 12):
        filled = fill_short_gaps(merged, POLLUTANT_COLS, max_gap=max_gap)
        row = {"max_gap_h": max_gap}
        for col in POLLUTANT_COLS:
            row[col.replace("_ugm3", "").upper()] = int(filled[f"{col}_imputed"].sum())
        rows.append(row)
    print(pd.DataFrame(rows).to_string(index=False))

    final = fill_short_gaps(merged, POLLUTANT_COLS, max_gap=3)

    print("\nNaN restants avec max_gap=3 :")
    print(final[[f"{c}_filled" for c in POLLUTANT_COLS]].isna().sum())

    print("\nContrôle vent (min/max) :")
    print(final[["wind_dir_sin", "wind_dir_cos"]].agg(["min", "max"]))

    # Les colonnes d'origine ne doivent pas avoir changé.
    assert final[POLLUTANT_COLS].equals(merged[POLLUTANT_COLS]), "Originals modified!"
    print("\nColonnes d'origine inchangées : OK")


if __name__ == "__main__":
    main()