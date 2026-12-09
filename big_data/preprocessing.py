"""
Preprocessing module for UK-AIR and weather data.
"""

from pathlib import Path

import pandas as pd


# Project root: parent directory of big_data/
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# UK-AIR source columns: (value, status, unit)
POLLUTANT_COLUMNS = {
    "co": (2, 3, 4),
    "pm10": (5, 6, 7),
    "no2": (11, 12, 13),
    "o3": (17, 18, 19),
    "pm25": (20, 21, 22),
    "so2": (23, 24, 25),
}

# Expected names protect us against unexpected CSV structure changes.
EXPECTED_COLUMNS = {
    2: "Carbon monoxide",
    5: "PM<sub>10</sub> particulate matter (Hourly measured)",
    11: "Nitrogen dioxide",
    17: "Ozone",
    20: "PM<sub>2.5</sub> particulate matter (Hourly measured)",
    23: "Sulphur dioxide",
}


def load_ukair_data(year: int) -> pd.DataFrame:
    """
    Load raw UK-AIR pollution measurements for a given year.

    The function preserves pollutant values, statuses and units as strings.
    Timestamp conversion and data cleaning are handled by later functions.

    Args:
        year: Data year (2024 or 2025).

    Returns:
        A DataFrame containing the raw timestamp components and six pollutants.
    """
    if year not in (2024, 2025):
        raise ValueError("Supported years are 2024 and 2025.")

    csv_path = PROJECT_ROOT / "data" / "raw" / f"MY1_{year}.csv"

    if not csv_path.exists():
        raise FileNotFoundError(f"UK-AIR file not found: {csv_path}")

    # The first four lines contain metadata; line 5 is the CSV header.
    df = pd.read_csv(
        csv_path,
        skiprows=4,
        dtype="string",
        keep_default_na=False,
    )

    # Validate the expected source structure.
    for index, expected_name in EXPECTED_COLUMNS.items():
        actual_name = df.columns[index]
        if actual_name != expected_name:
            raise ValueError(
                f"Unexpected UK-AIR column at index {index}: "
                f"expected {expected_name!r}, got {actual_name!r}"
            )

    # Preserve the original date and time separately.
    result = pd.DataFrame({
        "source_date": df.iloc[:, 0],
        "source_time": df.iloc[:, 1],
    })

    # Keep a raw timestamp string for the next preprocessing stage.
    result["timestamp_raw"] = (
        result["source_date"] + " " + result["source_time"]
    )

    # Extract each pollutant with its associated status and unit.
    for pollutant, (value_idx, status_idx, unit_idx) in POLLUTANT_COLUMNS.items():
        result[f"{pollutant}_raw"] = df.iloc[:, value_idx]
        result[f"{pollutant}_status"] = df.iloc[:, status_idx]
        result[f"{pollutant}_unit"] = df.iloc[:, unit_idx]

    return result


def normalize_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert source_date and source_time into UTC timestamps.

    Special case:
        24:00 is interpreted as midnight at the beginning of the next day.

    The original source_date, source_time and timestamp_raw columns
    are preserved.

    Args:
        df: DataFrame returned by load_ukair_data().

    Returns:
        A copy of the DataFrame with a timezone-aware timestamp column.
    """
    required_columns = {"source_date", "source_time"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            f"Missing required columns: {required_columns - set(df.columns)}"
        )

    result = df.copy()

    dates = pd.to_datetime(
        result["source_date"].str.strip(),
        format="%d-%m-%Y",
        errors="coerce",
    )

    times = result["source_time"].str.strip()

    # Accept regular hours (00:00 to 23:59) and the special value 24:00.
    valid_times = times.str.fullmatch(
        r"(?:[01]\d|2[0-3]):[0-5]\d|24:00"
    )

    invalid_rows = dates.isna() | ~valid_times

    if invalid_rows.any():
        examples = result.loc[
            invalid_rows, ["source_date", "source_time"]
        ].head(10)

        raise ValueError(
            "Invalid date/time values detected:\n"
            f"{examples.to_string(index=False)}"
        )

    # Convert 24:00 to 00:00, then add one day to its date.
    is_midnight_next_day = times.eq("24:00")
    normalized_times = times.where(~is_midnight_next_day, "00:00")

    time_deltas = pd.to_timedelta(normalized_times + ":00")

    timestamps = dates + time_deltas

    timestamps = timestamps + pd.to_timedelta(
        is_midnight_next_day.astype(int), unit="D"
    )

    result["timestamp"] = timestamps.dt.tz_localize("UTC")

    return result


def clean_pollutant_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create cleaned numeric pollutant columns and quality flags.

    Rules:
        - Empty values become NaN with flag 'missing'.
        - Negative concentrations become NaN with flag 'negative_invalid'.
        - Non-numeric values become NaN with flag 'invalid_numeric'.
        - Zero and positive concentrations are preserved with flag 'valid'.

    Raw values, statuses, units and timestamps remain unchanged.
    """
    result = df.copy()

    pollutants = ("co", "pm10", "no2", "o3", "pm25", "so2")

    for pollutant in pollutants:
        raw_column = f"{pollutant}_raw"

        if raw_column not in result.columns:
            raise ValueError(f"Missing required column: {raw_column}")

        raw_values = result[raw_column].str.strip()
        numeric_values = pd.to_numeric(raw_values, errors="coerce")

        is_missing = raw_values.eq("")
        is_invalid_numeric = ~is_missing & numeric_values.isna()
        is_negative = numeric_values.lt(0)

        # Keep valid zero and positive values; invalidate negative values.
        cleaned_values = numeric_values.mask(is_negative)

        quality_flags = pd.Series(
            "valid",
            index=result.index,
            dtype="string",
        )

        quality_flags.loc[is_missing] = "missing"
        quality_flags.loc[is_invalid_numeric] = "invalid_numeric"
        quality_flags.loc[is_negative] = "negative_invalid"

        result[f"{pollutant}_clean"] = cleaned_values
        result[f"{pollutant}_quality_flag"] = quality_flags

    return result


def convert_pollutant_units(df: pd.DataFrame) -> pd.DataFrame:
    """
    Harmonize all pollutant concentrations into µg/m³.

    CO is converted from mg/m³ to µg/m³.
    Other pollutants are already expressed in µg/m³.

    Original raw values, clean values and unit metadata
    are preserved.
    """

    expected_units = {
        "co": "mgm-3",
        "pm10": "ugm-3 (Ref.eq)",
        "no2": "ugm-3",
        "o3": "ugm-3",
        "pm25": "ugm-3 (BAM)",
        "so2": "ugm-3",
    }

    result = df.copy()

    for pollutant, expected_unit in expected_units.items():

        clean_column = f"{pollutant}_clean"
        unit_column = f"{pollutant}_unit"
        output_column = f"{pollutant}_ugm3"

        required = {clean_column, unit_column}

        if not required.issubset(result.columns):
            raise ValueError(
                f"Missing columns for {pollutant}: "
                f"{required - set(result.columns)}"
            )

        units = result[unit_column].astype("string").str.strip()

        # Detect unexpected non-empty units.
        unexpected = units.notna() & units.ne("")

        unexpected_values = set(units[unexpected].unique()) - {
            expected_unit
        }

        if unexpected_values:
            raise ValueError(
                f"Unexpected units for {pollutant}: "
                f"{unexpected_values}"
            )

        # A valid clean measurement must have a known unit.
        missing_unit = result[clean_column].notna() & (
            units.isna() | units.eq("")
        )

        if missing_unit.any():
            raise ValueError(
                f"{pollutant}: valid measurements with missing units: "
                f"{missing_unit.sum()}"
            )

        # Convert all concentrations to µg/m³.
        factor = 1000 if pollutant == "co" else 1

        result[output_column] = (
            result[clean_column].astype("Float64") * factor
        )

    return result


def analyze_missing_values(df: pd.DataFrame) -> dict:
    """
    Analyze missing and invalid pollutant measurements.

    Returns:
        Dictionary containing pollutant-level and
        timestamp-level missingness statistics.
    """

    pollutants = ["co", "pm10", "no2", "o3", "pm25", "so2"]

    clean_columns = [f"{p}_ugm3" for p in pollutants]

    for column in clean_columns:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    total_rows = len(df)

    # Raw missing values versus cleaned missing values.
    pollutant_stats = []

    for pollutant in pollutants:

        raw_column = f"{pollutant}_raw"
        clean_column = f"{pollutant}_ugm3"
        flag_column = f"{pollutant}_quality_flag"

        if raw_column in df.columns:
            raw_values = df[raw_column].astype("string").str.strip()

            raw_missing = (
                raw_values.isna() | raw_values.eq("")
            ).sum()
        else:
            raw_missing = None
        negative = (
            (df[flag_column] == "negative_invalid").sum()
            if flag_column in df.columns
            else None
        )

        clean_missing = df[clean_column].isna().sum()

        pollutant_stats.append({
            "pollutant": pollutant.upper(),
            "raw_missing": raw_missing,
            "negative_invalid": negative,
            "clean_missing": clean_missing,
            "valid": df[clean_column].notna().sum(),
            "missing_percent": round(
                clean_missing / total_rows * 100, 2
            ),
        })

    stats_df = pd.DataFrame(pollutant_stats)

    # Missingness at timestamp level.
    missing_matrix = df[clean_columns].isna()

    missing_per_hour = missing_matrix.sum(axis=1)

    complete_hours = (missing_per_hour == 0).sum()
    incomplete_hours = (missing_per_hour > 0).sum()
    fully_missing_hours = (missing_per_hour == 6).sum()

    return {
        "pollutant_stats": stats_df,
        "complete_hours": int(complete_hours),
        "incomplete_hours": int(incomplete_hours),
        "fully_missing_hours": int(fully_missing_hours),
        "missing_per_hour": missing_per_hour,
        "missing_matrix": missing_matrix,
    }


def analyze_missing_patterns(df: pd.DataFrame) -> dict:
    """
    Analyze temporal patterns of missing pollutant measurements.

    Returns:
        - gap_stats: statistics about consecutive missing sequences.
        - longest_gaps: five longest missing sequences per pollutant.
        - hourly_missing: missing rates by hour of day.
        - monthly_missing: missing rates by month.
        - simultaneous_missing: number of missing pollutants per timestamp.
    """

    pollutants = ["co", "pm10", "no2", "o3", "pm25", "so2"]

    if "timestamp" not in df.columns:
        raise ValueError("Missing timestamp column")

    if df["timestamp"].isna().any():
        raise ValueError("Null timestamps detected")

    if df["timestamp"].duplicated().any():
        raise ValueError("Duplicate timestamps detected")

    result = df.sort_values("timestamp").copy()

    gap_stats = []
    longest_gaps = []
    hourly_missing = []
    monthly_missing = []

    for pollutant in pollutants:

        column = f"{pollutant}_ugm3"

        if column not in result.columns:
            raise ValueError(f"Missing column: {column}")

        missing = result[column].isna()

        # Identify consecutive missing sequences.
        groups = (~missing).cumsum()

        gaps = (
            result.loc[missing]
            .assign(gap_group=groups[missing].to_numpy())
            .groupby("gap_group")
            .agg(
                start=("timestamp", "min"),
                end=("timestamp", "max"),
                duration=("timestamp", "size"),
            )
            .reset_index(drop=True)
        )

        if len(gaps) > 0:

            gap_stats.append({
                "pollutant": pollutant.upper(),
                "number_of_gaps": len(gaps),
                "max_gap_hours": int(gaps["duration"].max()),
                "mean_gap_hours": round(gaps["duration"].mean(), 2),
                "median_gap_hours": float(gaps["duration"].median()),
                "gaps_over_6h": int((gaps["duration"] > 6).sum()),
                "gaps_over_24h": int((gaps["duration"] > 24).sum()),
            })

            top_gaps = gaps.nlargest(5, "duration").copy()
            top_gaps.insert(0, "pollutant", pollutant.upper())

            longest_gaps.append(top_gaps)

        else:
            gap_stats.append({
                "pollutant": pollutant.upper(),
                "number_of_gaps": 0,
                "max_gap_hours": 0,
                "mean_gap_hours": 0,
                "median_gap_hours": 0,
                "gaps_over_6h": 0,
                "gaps_over_24h": 0,
            })

        # Missingness by hour of day.
        hourly = (
            pd.DataFrame({
                "hour": result["timestamp"].dt.hour,
                "missing": missing.astype(int),
            })
            .groupby("hour")
            .agg(
                missing_count=("missing", "sum"),
                total=("missing", "size"),
            )
            .reset_index()
        )

        hourly["missing_percent"] = (
            hourly["missing_count"] / hourly["total"] * 100
        ).round(2)

        hourly.insert(0, "pollutant", pollutant.upper())
        hourly_missing.append(hourly)

        # Missingness by month.
        monthly = (
            pd.DataFrame({
                "month": result["timestamp"].dt.month,
                "missing": missing.astype(int),
            })
            .groupby("month")
            .agg(
                missing_count=("missing", "sum"),
                total=("missing", "size"),
            )
            .reset_index()
        )

        monthly["missing_percent"] = (
            monthly["missing_count"] / monthly["total"] * 100
        ).round(2)

        monthly.insert(0, "pollutant", pollutant.upper())
        monthly_missing.append(monthly)

    missing_matrix = result[
        [f"{p}_ugm3" for p in pollutants]
    ].isna()

    simultaneous_missing = (
        missing_matrix.sum(axis=1)
        .value_counts()
        .sort_index()
        .rename_axis("missing_pollutants")
        .reset_index(name="number_of_hours")
    )

    return {
        "gap_stats": pd.DataFrame(gap_stats),
        "longest_gaps": (
            pd.concat(longest_gaps, ignore_index=True)
            if longest_gaps else pd.DataFrame()
        ),
        "hourly_missing": pd.concat(
            hourly_missing, ignore_index=True
        ),
        "monthly_missing": pd.concat(
            monthly_missing, ignore_index=True
        ),
        "simultaneous_missing": simultaneous_missing,
    }

import json


WEATHER_VARIABLES = {
    "temperature_2m": "temperature_c",
    "relative_humidity_2m": "humidity_pct",
    "wind_speed_10m": "wind_speed_ms",
    "wind_direction_10m": "wind_direction_deg",
    "surface_pressure": "pressure_hpa",
    "precipitation": "precipitation_mm",
}

EXPECTED_WEATHER_UNITS = {
    "temperature_2m": "°C",
    "relative_humidity_2m": "%",
    "wind_speed_10m": "m/s",
    "wind_direction_10m": "°",
    "surface_pressure": "hPa",
    "precipitation": "mm",
}


def load_weather_data(year: int) -> pd.DataFrame:
    """
    Load Open-Meteo hourly weather for one year.

    Timestamps are parsed as UTC. Units are validated against the
    expected values. Returns one row per hour.
    """
    if year not in (2024, 2025):
        raise ValueError("Supported years are 2024 and 2025.")

    path = PROJECT_ROOT / "data" / "raw" / f"weather_MY1_{year}.json"

    if not path.exists():
        raise FileNotFoundError(f"Weather file not found: {path}")

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    # Validate units.
    units = data["hourly_units"]
    for source_name, expected_unit in EXPECTED_WEATHER_UNITS.items():
        if units.get(source_name) != expected_unit:
            raise ValueError(
                f"Unexpected unit for {source_name}: "
                f"{units.get(source_name)!r} (expected {expected_unit!r})"
            )

    hourly = data["hourly"]

    # All arrays must have the same length as 'time'.
    n = len(hourly["time"])
    for name in WEATHER_VARIABLES:
        if len(hourly[name]) != n:
            raise ValueError(f"Length mismatch for {name}")

    df = pd.DataFrame({"timestamp": pd.to_datetime(hourly["time"], utc=True)})

    for source_name, target_name in WEATHER_VARIABLES.items():
        df[target_name] = pd.to_numeric(
            pd.Series(hourly[source_name]), errors="coerce"
        )

    if df["timestamp"].duplicated().any():
        raise ValueError("Duplicate weather timestamps detected")

    return df.sort_values("timestamp").reset_index(drop=True)


def merge_pollution_weather(
    pollution: pd.DataFrame,
    weather: pd.DataFrame,
) -> pd.DataFrame:
    """
    Left-join weather onto pollution using the UTC timestamp.

    Convention: pollution timestamps label the END of the hourly average.
    Weather timestamps are used as-is (same UTC axis).
    Rows without weather keep NaN values and are not removed.
    """
    for name, frame in (("pollution", pollution), ("weather", weather)):
        if "timestamp" not in frame.columns:
            raise ValueError(f"Missing timestamp column in {name}")
        if frame["timestamp"].duplicated().any():
            raise ValueError(f"Duplicate timestamps in {name}")

    n_before = len(pollution)

    merged = pollution.merge(weather, on="timestamp", how="left", validate="one_to_one")

    if len(merged) != n_before:
        raise ValueError(
            f"Row count changed after merge: {n_before} -> {len(merged)}"
        )

    return merged.sort_values("timestamp").reset_index(drop=True)

import numpy as np


def add_wind_components(df: pd.DataFrame) -> pd.DataFrame:
    """
    Encode wind direction (degrees) as sine and cosine.

    The original wind_direction_deg column is preserved.
    """
    if "wind_direction_deg" not in df.columns:
        raise ValueError("Missing column: wind_direction_deg")

    result = df.copy()
    radians = np.deg2rad(result["wind_direction_deg"])
    result["wind_dir_sin"] = np.sin(radians)
    result["wind_dir_cos"] = np.cos(radians)
    return result


def fill_short_gaps(
    df: pd.DataFrame,
    columns: list[str],
    max_gap: int = 3,
) -> pd.DataFrame:
    """
    Linearly interpolate only gaps of at most `max_gap` consecutive hours.

    Longer gaps are left untouched (NaN). For each column, creates:
        - <column>_filled   : values with short gaps interpolated
        - <column>_imputed  : True where a value was reconstructed

    The original columns are not modified.
    The DataFrame must be sorted and hourly-continuous.
    """
    if max_gap < 1:
        raise ValueError("max_gap must be >= 1")

    result = df.sort_values("timestamp").copy()

    # The interpolation assumes one row per hour with no missing timestamps.
    steps = result["timestamp"].diff().dropna()
    if not (steps == pd.Timedelta("1h")).all():
        raise ValueError("Timestamps must be continuous at 1h intervals")

    for column in columns:
        if column not in result.columns:
            raise ValueError(f"Missing column: {column}")

        series = result[column].astype("float64")
        is_na = series.isna()

        # Length of the NaN run each missing value belongs to.
        run_id = (~is_na).cumsum()
        run_length = is_na.groupby(run_id).transform("sum")

        interpolated = series.interpolate(method="linear", limit_area="inside")

        fill_mask = is_na & (run_length <= max_gap) & interpolated.notna()

        result[f"{column}_filled"] = series.where(~fill_mask, interpolated)
        result[f"{column}_imputed"] = fill_mask

    return result