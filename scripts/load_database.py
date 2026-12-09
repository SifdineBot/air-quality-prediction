import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from big_data.database import (
    STATION,
    create_schema,
    get_connection,
    load_parquet,
    upsert_station,
)


def main():
    conn = get_connection()
    try:
        create_schema(conn)
        upsert_station(conn, STATION)
        n = load_parquet(conn, STATION["station_id"])
        print(f"Lignes chargées pour {STATION['station_id']} : {n}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()