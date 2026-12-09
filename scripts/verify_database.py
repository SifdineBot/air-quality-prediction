import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd

from big_data.database import (
    DATA_COLUMNS,
    PARQUET_PATH,
    POLLUTANTS,
    get_connection,
)

STATION_ID = "MY1"


def fetch_table(conn) -> pd.DataFrame:
    cols = ", ".join(["timestamp", *DATA_COLUMNS])
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT {cols} FROM air_quality_hourly "
            "WHERE station_id = %s ORDER BY timestamp",
            (STATION_ID,),
        )
        rows = cur.fetchall()
        names = [d[0] for d in cur.description]
    return pd.DataFrame(rows, columns=names)


def main():
    ref = pd.read_parquet(PARQUET_PATH)
    ref["timestamp"] = pd.to_datetime(ref["timestamp"], utc=True)
    ref = ref.sort_values("timestamp").reset_index(drop=True)

    conn = get_connection()
    try:
        db = fetch_table(conn)

        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM stations")
            n_stations = cur.fetchone()[0]
            cur.execute(
                "SELECT date_trunc('month', timestamp) AS month, "
                "round(avg(no2_ugm3_filled)::numeric, 2) "
                "FROM air_quality_hourly WHERE station_id = %s "
                "GROUP BY 1 ORDER BY 1 LIMIT 3",
                (STATION_ID,),
            )
            monthly = cur.fetchall()
    finally:
        conn.close()

    db["timestamp"] = pd.to_datetime(db["timestamp"], utc=True)

    all_ok = len(ref) == len(db) and (ref["timestamp"] == db["timestamp"]).all()
    print(f"Lignes Parquet : {len(ref)} | Lignes PostgreSQL : {len(db)}")
    print(f"Timestamps identiques : {all_ok} | Stations : {n_stations}\n")

    if not all_ok:
        print("RÉSULTAT : FAIL")
        return

    for col in DATA_COLUMNS:
        if col.endswith(("_quality_flag", "_status")):
            a = ref[col].astype(object).where(ref[col].notna(), None).tolist()
            b = db[col].astype(object).where(db[col].notna(), None).tolist()
            ok = a == b
        elif col.endswith("_imputed"):
            ok = (ref[col].to_numpy(dtype=bool) == db[col].to_numpy(dtype=bool)).all()
        else:
            a = pd.to_numeric(ref[col]).to_numpy(dtype="float64", na_value=np.nan)
            b = pd.to_numeric(db[col]).to_numpy(dtype="float64", na_value=np.nan)
            ok = np.allclose(a, b, rtol=1e-12, atol=1e-12, equal_nan=True)
        if not ok:
            print(f"{col:25s} DIFFERENT")
        all_ok &= bool(ok)

    print("Résumé par polluant (NULL dans la base) :")
    for p in POLLUTANTS:
        print(f"  {p:5s} NULL _ugm3={int(db[f'{p}_ugm3'].isna().sum()):5d} | "
              f"NULL _filled={int(db[f'{p}_ugm3_filled'].isna().sum()):5d} | "
              f"imputées={int(db[f'{p}_ugm3_imputed'].sum()):4d}")

    print("\nExemple de requête (NO2 moyen par mois, 3 premiers mois) :")
    for month, avg in monthly:
        print(f"  {month:%Y-%m} : {avg}")

    print("\nRÉSULTAT :", "PASS" if all_ok else "FAIL")


if __name__ == "__main__":
    main()