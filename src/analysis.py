import pandas as pd


def analyze_joint_outages(
    df: pd.DataFrame,
    pollutants: list[str] | None = None,
    threshold: int = 3,
    expected_interval: str = "1h",
    unit_suffix: str = "_ugm3",
) -> dict:
    """Identifie les périodes où au moins `threshold` polluants sont manquants."""
    pollutants = pollutants or ["co", "pm10", "no2", "o3", "pm25", "so2"]
    value_cols = [f"{p}{unit_suffix}" for p in pollutants]

    required = ["timestamp", *value_cols]
    missing_cols = [c for c in required if c not in df.columns]
    if missing_cols:
        raise KeyError(f"Colonnes manquantes : {missing_cols}")

    result = df.sort_values("timestamp").copy()

    if not pd.api.types.is_datetime64_any_dtype(result["timestamp"]):
        result["timestamp"] = pd.to_datetime(result["timestamp"], errors="raise")

    if result["timestamp"].isna().any():
        raise ValueError("Null timestamps detected")
    if result["timestamp"].duplicated().any():
        raise ValueError("Duplicate timestamps detected")

    empty_return = {
        "interval_stats": pd.DataFrame(columns=["interval", "count"]),
        "joint_outages": pd.DataFrame(columns=[
            "start", "end", "n_points", "duration",
            "avg_missing_pollutants", "max_missing_pollutants",
        ]),
        "hours_with_3plus_missing": 0,
        "is_continuous": False,
        "non_standard_intervals": pd.DataFrame(columns=["interval", "count"]),
    }
    if result.empty:
        return empty_return

    intervals = result["timestamp"].diff().dropna()
    interval_stats = (
        intervals.value_counts()
        .rename_axis("interval")
        .reset_index(name="count")
        .sort_values("interval")
    )

    expected = pd.Timedelta(expected_interval)
    non_standard_intervals = interval_stats[
        interval_stats["interval"] != expected
    ]
    is_continuous = non_standard_intervals.empty

    missing_matrix = result[value_cols].isna()
    missing_count = missing_matrix.sum(axis=1)
    affected = missing_count >= threshold

    if not affected.any():
        outages = empty_return["joint_outages"]
    else:
        groups = (~affected).cumsum()
        outages = (
            result.loc[affected]
            .assign(
                missing_count=missing_count[affected].to_numpy(),
                group=groups[affected].to_numpy(),
            )
            .groupby("group")
            .agg(
                start=("timestamp", "min"),
                end=("timestamp", "max"),
                n_points=("timestamp", "size"),
                avg_missing_pollutants=("missing_count", "mean"),
                max_missing_pollutants=("missing_count", "max"),
            )
            .reset_index(drop=True)
        )
        outages["duration"] = outages["end"] - outages["start"]
        outages = outages.sort_values("duration", ascending=False)

    return {
        "interval_stats": interval_stats,
        "joint_outages": outages,
        "hours_with_3plus_missing": int(affected.sum()),
        "is_continuous": bool(is_continuous),
        "non_standard_intervals": non_standard_intervals,
    }


def analyze_pollutant_statistics(
    df: pd.DataFrame,
    pollutants: list[str] | None = None,
    unit_suffix: str = "_ugm3",
    year: int | None = None,
) -> pd.DataFrame:
    """
    Calculate descriptive statistics and distribution shape
    for each pollutant.

    Missing values are excluded.
    The original DataFrame is not modified.
    """

    pollutants = pollutants or [
        "co", "pm10", "no2", "o3", "pm25", "so2"
    ]

    records = []

    for pollutant in pollutants:
        column = f"{pollutant}{unit_suffix}"

        if column not in df.columns:
            raise KeyError(f"Missing column: {column}")

        values = pd.to_numeric(
            df[column], errors="coerce"
        ).dropna()

        if values.empty:
            records.append({
                "year": year,
                "pollutant": pollutant.upper(),
                "count": 0,
                "mean": float("nan"),
                "median": float("nan"),
                "std": float("nan"),
                "min": float("nan"),
                "q25": float("nan"),
                "q50": float("nan"),
                "q75": float("nan"),
                "q95": float("nan"),
                "q99": float("nan"),
                "max": float("nan"),
                "skewness": float("nan"),
                "kurtosis": float("nan"),
            })
            continue

        records.append({
            "year": year,
            "pollutant": pollutant.upper(),
            "count": int(values.count()),
            "mean": values.mean(),
            "median": values.median(),
            "std": values.std(),
            "min": values.min(),
            "q25": values.quantile(0.25),
            "q50": values.quantile(0.50),
            "q75": values.quantile(0.75),
            "q95": values.quantile(0.95),
            "q99": values.quantile(0.99),
            "max": values.max(),
            "skewness": values.skew(),
            "kurtosis": values.kurt(),
        })

    return pd.DataFrame(records)

def analyze_outliers_iqr(
    df: pd.DataFrame,
    pollutants: list[str] | None = None,
    unit_suffix: str = "_ugm3",
    factor: float = 1.5,
) -> pd.DataFrame:
    """
    Detect statistical outliers using the IQR method.

    Does not modify the original DataFrame.
    Outliers are flagged, not removed.
    """

    pollutants = pollutants or [
        "co", "pm10", "no2", "o3", "pm25", "so2"
    ]

    if factor <= 0:
        raise ValueError("factor must be positive")

    records = []

    for pollutant in pollutants:
        column = f"{pollutant}{unit_suffix}"

        if column not in df.columns:
            raise KeyError(f"Missing column: {column}")

        values = pd.to_numeric(df[column], errors="coerce").dropna()

        if values.empty:
            records.append({
                "pollutant": pollutant.upper(),
                "count": 0,
                "q1": float("nan"),
                "q3": float("nan"),
                "iqr": float("nan"),
                "lower_bound": float("nan"),
                "upper_bound": float("nan"),
                "outliers_below": 0,
                "outliers_above": 0,
                "total_outliers": 0,
                "outlier_percentage": 0.0,
                "min_outlier": float("nan"),
                "max_outlier": float("nan"),
            })
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        lower_bound = q1 - factor * iqr
        upper_bound = q3 + factor * iqr

        below = values[values < lower_bound]
        above = values[values > upper_bound]
        outliers = pd.concat([below, above])

        total_outliers = len(outliers)

        records.append({
            "pollutant": pollutant.upper(),
            "count": int(values.count()),
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
            "outliers_below": len(below),
            "outliers_above": len(above),
            "total_outliers": total_outliers,
            "outlier_percentage": (
                total_outliers / len(values) * 100
            ),
            "min_outlier": (
                outliers.min() if total_outliers else float("nan")
            ),
            "max_outlier": (
                outliers.max() if total_outliers else float("nan")
            ),
        })

    return pd.DataFrame(records)

def extract_iqr_outliers(
    df: pd.DataFrame,
    pollutants: list[str] | None = None,
    unit_suffix: str = "_ugm3",
    factor: float = 1.5,
) -> pd.DataFrame:
    """
    Extract IQR outliers with their timestamps.

    Does not modify the original DataFrame.
    """

    pollutants = pollutants or [
        "co", "pm10", "no2", "o3", "pm25", "so2"
    ]

    if "timestamp" not in df.columns:
        raise KeyError("Missing column: timestamp")

    if factor <= 0:
        raise ValueError("factor must be positive")

    records = []

    for pollutant in pollutants:
        column = f"{pollutant}{unit_suffix}"

        if column not in df.columns:
            raise KeyError(f"Missing column: {column}")

        values = pd.to_numeric(df[column], errors="coerce")
        valid = values.dropna()

        if valid.empty:
            continue

        q1 = valid.quantile(0.25)
        q3 = valid.quantile(0.75)
        iqr = q3 - q1

        lower_bound = q1 - factor * iqr
        upper_bound = q3 + factor * iqr

        mask = values.notna() & (
            (values < lower_bound) | (values > upper_bound)
        )

        outliers = df.loc[mask, ["timestamp"]].copy()

        if outliers.empty:
            continue

        outliers["pollutant"] = pollutant.upper()
        outliers["value"] = values.loc[mask].to_numpy()
        outliers["lower_bound"] = lower_bound
        outliers["upper_bound"] = upper_bound
        outliers["outlier_side"] = (
            outliers["value"].apply(
                lambda x: "below" if x < lower_bound else "above"
            )
        )

        records.append(outliers)

    columns = [
        "timestamp", "pollutant", "value",
        "lower_bound", "upper_bound", "outlier_side"
    ]

    if not records:
        return pd.DataFrame(columns=columns)

    return (
        pd.concat(records, ignore_index=True)
        .sort_values(["timestamp", "pollutant"])
        .reset_index(drop=True)
    )
