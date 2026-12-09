import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
from pyspark.sql import functions as F

from big_data.preprocessing import (
    load_ukair_data,
    normalize_timestamps,
    clean_pollutant_values,
    convert_pollutant_units,
    load_weather_data,
    merge_pollution_weather,
    add_wind_components,
)
from big_data.spark_pipeline import PROCESSED_DIR, get_spark

POLLUTANTS = ("co", "pm10", "no2", "o3", "pm25", "so2")
NUMERIC_COLS = (
    [f"{p}_ugm3" for p in POLLUTANTS]
    + ["temperature_c", "humidity_pct", "wind_speed_ms",
       "wind_direction_deg", "pressure_hpa", "precipitation_mm",
       "wind_dir_sin", "wind_dir_cos"]
)
FLAG_COLS = [f"{p}_quality_flag" for p in POLLUTANTS]


def pandas_reference() -> pd.DataFrame:
    pollution = []
    for year in (2024, 2025):
        df = load_ukair_data(year)
        df = normalize_timestamps(df)
        df = clean_pollutant_values(df)
        pollution.append(convert_pollutant_units(df))
    pollution = pd.concat(pollution, ignore_index=True)

    weather = pd.concat(
        [load_weather_data(y) for y in (2024, 2025)], ignore_index=True
    )

    merged = add_wind_components(merge_pollution_weather(pollution, weather))
    merged["ts"] = merged["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return merged.sort_values("ts").reset_index(drop=True)


def spark_result() -> pd.DataFrame:
    spark = get_spark("compare")
    try:
        df = spark.read.parquet(str(PROCESSED_DIR / "spark_stage1.parquet"))
        df = df.withColumn(
            "ts", F.date_format("timestamp", "yyyy-MM-dd HH:mm:ss")
        )
        keep = ["ts", *NUMERIC_COLS, *FLAG_COLS]
        return df.select(*keep).toPandas().sort_values("ts").reset_index(drop=True)
    finally:
        spark.stop()


def main():
    ref = pandas_reference()
    out = spark_result()

    print(f"Lignes Pandas : {len(ref)} | Lignes Spark : {len(out)}")
    all_ok = len(ref) == len(out) and (ref["ts"] == out["ts"]).all()
    print(f"Timestamps identiques : {all_ok}\n")

    for col in NUMERIC_COLS:
        a = ref[col].to_numpy(dtype="float64", na_value=np.nan)
        b = out[col].to_numpy(dtype="float64", na_value=np.nan)
        ok = np.allclose(a, b, rtol=1e-9, atol=1e-12, equal_nan=True)
        print(f"{col:22s} {'OK' if ok else 'DIFFERENT'} "
              f"(NaN Pandas={np.isnan(a).sum()}, Spark={np.isnan(b).sum()})")
        all_ok &= ok

    for col in FLAG_COLS:
        ok = (ref[col].astype(str).to_numpy() == out[col].astype(str).to_numpy()).all()
        print(f"{col:22s} {'OK' if ok else 'DIFFERENT'}")
        all_ok &= ok

    print("\nRÉSULTAT :", "PASS" if all_ok else "FAIL")


if __name__ == "__main__":
    main()