
import sys
from pathlib import Path

import pandas as pd

# Add project root to Python module search path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from big_data.preprocessing import (
    load_ukair_data,
    normalize_timestamps,
    clean_pollutant_values,
    convert_pollutant_units,
)

from src.analysis import analyze_pollutant_statistics


def prepare_data(year: int) -> pd.DataFrame:
    """Load and preprocess pollution data."""

    print(f"\nPréparation des données {year}...")

    df = load_ukair_data(year)
    df = normalize_timestamps(df)
    df = clean_pollutant_values(df)
    df = convert_pollutant_units(df)

    print(f"Dimensions : {df.shape}")

    return df


def main():

    all_results = []

    for year in (2024, 2025):

        df = prepare_data(year)

        statistics = analyze_pollutant_statistics(
            df,
            year=year,
        )

        all_results.append(statistics)

        print(f"\nStatistiques descriptives {year}")
        print(statistics.round(3).to_string(index=False))

    # Combine both years
    comparison = pd.concat(
        all_results,
        ignore_index=True,
    )

    # Create reports directory
    output_dir = PROJECT_ROOT / "reports"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export CSV
    output_file = output_dir / "statistical_analysis.csv"

    comparison.to_csv(
        output_file,
        index=False,
        float_format="%.4f",
    )

    print("\n" + "=" * 60)
    print("ANALYSE STATISTIQUE TERMINÉE")
    print("=" * 60)

    print(f"Fichier sauvegardé : {output_file}")


if __name__ == "__main__":
    main()
