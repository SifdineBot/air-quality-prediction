import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import numpy as np
from pyspark.sql import functions as F

from big_data.preprocessing import fill_short_gaps
from big_data.spark_pipeline import PROCESSED_DIR, get_spark
from compare_spark_pandas import pandas_reference

POLLUTANT_COLS = [f"{p}_ugm3" for p in ("co", "pm10", "no2", "o3", "pm25", "so2")]


def main():
    ref = fill_short_gaps(pandas_reference(), POLLUTANT_COLS, max_gap=3)
    ref = ref.assign(ts=ref["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"))
    ref = ref.sort_values("ts").reset_index(drop=True)

    spark = get_spark("compare-filled")
    try:
        df = spark.read.parquet(str(PROCESSED_DIR / "air_quality_dataset.parquet"))
        df = df.withColumn("ts", F.date_format("timestamp", "yyyy-MM-dd HH:mm:ss"))
        cols = ["ts"] + [f"{c}_filled" for c in POLLUTANT_COLS] \
                      + [f"{c}_imputed" for c in POLLUTANT_COLS]
        out = df.select(*cols).toPandas().sort_values("ts").reset_index(drop=True)
    finally:
        spark.stop()

    all_ok = len(ref) == len(out) and (ref["ts"] == out["ts"]).all()
    print(f"Lignes Pandas : {len(ref)} | Lignes Spark : {len(out)}\n")

    for c in POLLUTANT_COLS:
        a = ref[f"{c}_filled"].to_numpy(dtype="float64", na_value=np.nan)
        b = out[f"{c}_filled"].to_numpy(dtype="float64", na_value=np.nan)
        ok_val = np.allclose(a, b, rtol=1e-9, atol=1e-9, equal_nan=True)

        ia = ref[f"{c}_imputed"].to_numpy(dtype=bool)
        ib = out[f"{c}_imputed"].to_numpy(dtype=bool)
        ok_flag = (ia == ib).all()

        print(f"{c:10s} filled={'OK' if ok_val else 'DIFFERENT'} "
              f"imputed={'OK' if ok_flag else 'DIFFERENT'} "
              f"(reconstituées Pandas={ia.sum()}, Spark={ib.sum()}, "
              f"NaN restants Spark={np.isnan(b).sum()})")
        all_ok &= ok_val and ok_flag

    print("\nRÉSULTAT :", "PASS" if all_ok else "FAIL")


if __name__ == "__main__":
    main()