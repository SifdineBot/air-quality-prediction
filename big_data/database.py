"""
PostgreSQL storage for the air-quality dataset.

Connection settings come from environment variables:
DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD (required).
"""

import os
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PARQUET_PATH = PROJECT_ROOT / "data" / "processed" / "air_quality_dataset.parquet"

POLLUTANTS = ("co", "pm10", "no2", "o3", "pm25", "so2")

WEATHER_COLUMNS = [
    "temperature_c",
    "humidity_pct",
    "wind_speed_ms",
    "wind_direction_deg",
    "pressure_hpa",
    "precipitation_mm",
    "wind_dir_sin",
    "wind_dir_cos",
]

STATION = {
    "station_id": "MY1",
    "name": "London Marylebone Road",
    "latitude": 51.5225,   # approximate: check against the UK-AIR station page
    "longitude": -0.1546,
    "station_type": "Urban traffic",
}


def pollutant_columns() -> list[str]:
    """Data columns stored for each pollutant."""
    cols = []
    for p in POLLUTANTS:
        cols += [
            f"{p}_ugm3",
            f"{p}_ugm3_filled",
            f"{p}_ugm3_imputed",
            f"{p}_quality_flag",
            f"{p}_status",
        ]
    return cols


DATA_COLUMNS = pollutant_columns() + WEATHER_COLUMNS


def get_connection():
    password = os.environ.get("DB_PASSWORD")
    if not password:
        raise RuntimeError("DB_PASSWORD environment variable is not set")
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "air_quality"),
        user=os.environ.get("DB_USER", "airquality"),
        password=password,
    )


def _column_ddl() -> str:
    lines = []
    for p in POLLUTANTS:
        lines += [
            f"{p}_ugm3 DOUBLE PRECISION CHECK ({p}_ugm3 >= 0)",
            f"{p}_ugm3_filled DOUBLE PRECISION CHECK ({p}_ugm3_filled >= 0)",
            f"{p}_ugm3_imputed BOOLEAN NOT NULL DEFAULT FALSE",
            f"{p}_quality_flag TEXT",
            f"{p}_status TEXT",
        ]
    lines += [
        "temperature_c DOUBLE PRECISION",
        "humidity_pct DOUBLE PRECISION CHECK (humidity_pct BETWEEN 0 AND 100)",
        "wind_speed_ms DOUBLE PRECISION CHECK (wind_speed_ms >= 0)",
        "wind_direction_deg DOUBLE PRECISION "
        "CHECK (wind_direction_deg BETWEEN 0 AND 360)",
        "pressure_hpa DOUBLE PRECISION",
        "precipitation_mm DOUBLE PRECISION CHECK (precipitation_mm >= 0)",
        "wind_dir_sin DOUBLE PRECISION CHECK (wind_dir_sin BETWEEN -1 AND 1)",
        "wind_dir_cos DOUBLE PRECISION CHECK (wind_dir_cos BETWEEN -1 AND 1)",
    ]
    return ",\n    ".join(lines)


def create_schema(conn) -> None:
    """Create tables and indexes if they do not exist."""
    ddl = f"""
    CREATE TABLE IF NOT EXISTS stations (
        station_id   TEXT PRIMARY KEY,
        name         TEXT NOT NULL,
        latitude     DOUBLE PRECISION NOT NULL,
        longitude    DOUBLE PRECISION NOT NULL,
        station_type TEXT
    );

    CREATE TABLE IF NOT EXISTS air_quality_hourly (
        station_id TEXT NOT NULL REFERENCES stations (station_id),
        timestamp  TIMESTAMPTZ NOT NULL,
        {_column_ddl()},
        PRIMARY KEY (station_id, timestamp)
    );

    CREATE INDEX IF NOT EXISTS idx_air_quality_timestamp
        ON air_quality_hourly (timestamp);
    """
    with conn.cursor() as cur:
        cur.execute(ddl)
    conn.commit()


def upsert_station(conn, station: dict) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO stations (station_id, name, latitude, longitude, station_type)
            VALUES (%(station_id)s, %(name)s, %(latitude)s, %(longitude)s,
                    %(station_type)s)
            ON CONFLICT (station_id) DO UPDATE SET
                name = EXCLUDED.name,
                latitude = EXCLUDED.latitude,
                longitude = EXCLUDED.longitude,
                station_type = EXCLUDED.station_type
            """,
            station,
        )
    conn.commit()


def load_parquet(conn, station_id: str = "MY1", path: Path = PARQUET_PATH) -> int:
    """
    Replace all rows of one station with the content of the Parquet dataset.

    Runs in a single transaction: either everything loads, or nothing changes.
    """
    df = pd.read_parquet(path)

    required = ["timestamp", *DATA_COLUMNS]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise KeyError(f"Columns missing in Parquet: {missing}")

    df = df[required].copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    if df["timestamp"].duplicated().any():
        raise ValueError("Duplicate timestamps in dataset")

    # NaN / NA -> None so that PostgreSQL stores NULL.
    df = df.astype(object).where(df.notna(), None)

    columns = ["station_id", "timestamp", *DATA_COLUMNS]
    rows = [(station_id, *row) for row in df.itertuples(index=False, name=None)]

    insert_sql = f"INSERT INTO air_quality_hourly ({', '.join(columns)}) VALUES %s"

    try:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM air_quality_hourly WHERE station_id = %s",
                (station_id,),
            )
            execute_values(cur, insert_sql, rows, page_size=1000)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return len(rows)