"""
Spark pipeline: UK-AIR pollution + Open-Meteo weather.

Reproduces the Pandas preprocessing steps in distributed form:
timestamp normalisation, cleaning, unit conversion, merge, wind encoding.
"""

from pathlib import Path

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from big_data.preprocessing import POLLUTANT_COLUMNS

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

YEARS = (2024, 2025)
N_SOURCE_COLUMNS = 26  # highest UK-AIR column index used is 25

WEATHER_VARIABLES = {
    "temperature_2m": "temperature_c",
    "relative_humidity_2m": "humidity_pct",
    "wind_speed_10m": "wind_speed_ms",
    "wind_direction_10m": "wind_direction_deg",
    "surface_pressure": "pressure_hpa",
    "precipitation": "precipitation_mm",
}


def get_spark(app_name: str = "air-quality-pipeline") -> SparkSession:
    """Create a local Spark session with UTC as session time zone."""
    spark = (
        SparkSession.builder
        .master("local[*]")
        .appName(app_name)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.driver.host", "127.0.0.1")
        # Invalid numeric strings become null instead of raising errors,
        # which mirrors pd.to_numeric(errors="coerce").
        .config("spark.sql.ansi.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def load_ukair_spark(spark: SparkSession, year: int) -> DataFrame:
    """Read one UK-AIR CSV and return timestamp + cleaned pollutants (µg/m³)."""
    path = RAW_DIR / f"MY1_{year}.csv"
    if not path.exists():
        raise FileNotFoundError(f"UK-AIR file not found: {path}")

    # Explicit all-string schema: the metadata lines have a different
    # number of fields, so schema inference would be unreliable.
    schema = StructType([
        StructField(f"c{i}", StringType(), True)
        for i in range(N_SOURCE_COLUMNS)
    ])

    raw = spark.read.csv(str(path), schema=schema, header=False)

    date_str = F.trim(F.col("c0"))
    time_str = F.trim(F.col("c1"))

    # Keep only measurement rows (drops metadata lines and the header).
    is_measurement = (
        date_str.rlike(r"^\d{2}-\d{2}-\d{4}$")
        & time_str.rlike(r"^(?:(?:[01]\d|2[0-3]):[0-5]\d|24:00)$")
    )
    df = raw.filter(is_measurement)

    # 24:00 means 00:00 on the following day.
    is_24 = time_str == "24:00"
    base_ts = F.to_timestamp(
        F.concat_ws(" ", date_str, F.when(is_24, F.lit("00:00")).otherwise(time_str)),
        "dd-MM-yyyy HH:mm",
    )
    timestamp = F.when(is_24, base_ts + F.expr("INTERVAL 1 DAY")).otherwise(base_ts)

    columns = [timestamp.alias("timestamp")]

    for pollutant, (value_idx, status_idx, unit_idx) in POLLUTANT_COLUMNS.items():
        raw_value = F.trim(F.col(f"c{value_idx}"))
        numeric = raw_value.cast("double")

        flag = (
            F.when(numeric.isNull() & (raw_value.isNull() | (raw_value == "")), "missing")
            .when(numeric.isNull(), "invalid_numeric")
            .when(numeric < 0, "negative_invalid")
            .otherwise("valid")
        )

        clean = F.when(numeric < 0, F.lit(None).cast("double")).otherwise(numeric)
        factor = 1000.0 if pollutant == "co" else 1.0  # CO: mg/m³ -> µg/m³

        columns += [
            (clean * F.lit(factor)).alias(f"{pollutant}_ugm3"),
            flag.alias(f"{pollutant}_quality_flag"),
            F.trim(F.col(f"c{status_idx}")).alias(f"{pollutant}_status"),
            F.trim(F.col(f"c{unit_idx}")).alias(f"{pollutant}_unit"),
        ]

    return df.select(*columns)


def load_weather_spark(spark: SparkSession, year: int) -> DataFrame:
    """Read one Open-Meteo JSON and return one row per hour."""
    path = RAW_DIR / f"weather_MY1_{year}.json"
    if not path.exists():
        raise FileNotFoundError(f"Weather file not found: {path}")

    raw = spark.read.option("multiLine", True).json(str(path))

    names = ["time", *WEATHER_VARIABLES]
    zipped = raw.select(
        F.explode(
            F.arrays_zip(*[F.col(f"hourly.{n}").alias(n) for n in names])
        ).alias("z")
    )

    columns = [
        F.to_timestamp(F.col("z.time"), "yyyy-MM-dd'T'HH:mm").alias("timestamp")
    ]
    for source_name, target_name in WEATHER_VARIABLES.items():
        columns.append(F.col(f"z.{source_name}").cast("double").alias(target_name))

    return zipped.select(*columns)


def _union_years(frames: list[DataFrame]) -> DataFrame:
    result = frames[0]
    for frame in frames[1:]:
        result = result.unionByName(frame)
    return result


def build_dataset(spark: SparkSession) -> DataFrame:
    """Load both years, merge pollution and weather, add wind components."""
    pollution = _union_years([load_ukair_spark(spark, y) for y in YEARS])
    weather = _union_years([load_weather_spark(spark, y) for y in YEARS])

    n_pollution = pollution.count()
    if pollution.filter(F.col("timestamp").isNull()).count() > 0:
        raise ValueError("Null timestamps in pollution data")
    if pollution.select("timestamp").distinct().count() != n_pollution:
        raise ValueError("Duplicate timestamps in pollution data")
    if weather.select("timestamp").distinct().count() != weather.count():
        raise ValueError("Duplicate timestamps in weather data")

    merged = pollution.join(weather, on="timestamp", how="left")

    if merged.count() != n_pollution:
        raise ValueError("Row count changed after merge")

    radians = F.radians(F.col("wind_direction_deg"))
    merged = (
        merged
        .withColumn("wind_dir_sin", F.sin(radians))
        .withColumn("wind_dir_cos", F.cos(radians))
    )

    return merged.orderBy("timestamp")

def fill_short_gaps_spark(
    df: DataFrame,
    columns: list[str],
    max_gap: int = 3,
) -> DataFrame:
    """
    Linearly interpolate gaps of at most `max_gap` consecutive hours.

    Creates <column>_filled and <column>_imputed for each column.
    Original columns are untouched. Longer gaps stay null.
    """
    if max_gap < 1:
        raise ValueError("max_gap must be >= 1")

    # The gap length is derived from timestamps, so the series must be
    # hourly-continuous (one row per hour, no missing hours).
    n_rows = df.count()
    bounds = df.agg(
        F.min("timestamp").alias("mn"), F.max("timestamp").alias("mx")
    ).first()
    expected = int((bounds["mx"] - bounds["mn"]).total_seconds() // 3600) + 1
    if n_rows != expected:
        raise ValueError(
            f"Series not hourly-continuous: {n_rows} rows, expected {expected}"
        )

    # No partitionBy: valid for a single station. With several stations,
    # add partitionBy("station") to each window.
    w_all = Window.orderBy("timestamp")
    w_prev = w_all.rowsBetween(Window.unboundedPreceding, Window.currentRow)
    w_next = w_all.rowsBetween(Window.currentRow, Window.unboundedFollowing)

    ts = F.unix_timestamp("timestamp")
    result = df

    for name in columns:
        value = F.col(name)
        known_ts = F.when(value.isNotNull(), ts)

        prev_v = F.last(value, ignorenulls=True).over(w_prev)
        prev_t = F.last(known_ts, ignorenulls=True).over(w_prev)
        next_v = F.first(value, ignorenulls=True).over(w_next)
        next_t = F.first(known_ts, ignorenulls=True).over(w_next)

        gap_hours = (next_t - prev_t) / 3600 - 1

        can_fill = F.coalesce(
            value.isNull()
            & prev_v.isNotNull()
            & next_v.isNotNull()
            & (gap_hours <= max_gap),
            F.lit(False),
        )

        interpolated = prev_v + (next_v - prev_v) * (ts - prev_t) / (next_t - prev_t)

        result = (
            result
            .withColumn(f"{name}_filled", F.when(can_fill, interpolated).otherwise(value))
            .withColumn(f"{name}_imputed", can_fill)
        )

    return result


def build_final_dataset(spark: SparkSession, max_gap: int = 3) -> DataFrame:
    """Stage 1 dataset + short-gap interpolation of the six pollutants."""
    dataset = build_dataset(spark)
    pollutant_cols = [f"{p}_ugm3" for p in POLLUTANT_COLUMNS]
    return fill_short_gaps_spark(dataset, pollutant_cols, max_gap=max_gap).orderBy("timestamp")

def main() -> None:
    spark = get_spark()
    try:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        final = build_final_dataset(spark, max_gap=3)

        output = PROCESSED_DIR / "air_quality_dataset.parquet"
        try:
            final.write.mode("overwrite").parquet(str(output))
        except Exception:
            # Windows fallback when Hadoop winutils.exe / HADOOP_HOME is unavailable
            import shutil
            if output.exists() and output.is_dir():
                shutil.rmtree(output, ignore_errors=True)
            final.toPandas().to_parquet(output, index=False)

        print(f"Lignes écrites : {final.count()}")
        print(f"Colonnes       : {len(final.columns)}")
        print(f"Parquet        : {output}")
    finally:
        spark.stop()

if __name__ == "__main__":
    main()