import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from big_data.database import PARQUET_PATH

OUTPUT = PROJECT_ROOT / "data" / "processed" / "air_quality_dataset.csv"


def main():
    df = pd.read_parquet(PARQUET_PATH)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    df.to_csv(OUTPUT, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")
    print(f"{len(df)} lignes, {len(df.columns)} colonnes -> {OUTPUT}")
    print("\nColonnes :")
    for c in df.columns:
        print(f"  {c}")


if __name__ == "__main__":
    main()