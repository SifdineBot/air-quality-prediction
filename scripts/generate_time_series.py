
import sys
from pathlib import Path

# Add project root to Python module search path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib.pyplot as plt

from big_data.preprocessing import (
    load_ukair_data,
    normalize_timestamps,
    clean_pollutant_values,
    convert_pollutant_units,
)

from src.visualization import plot_time_series


def prepare_data(year: int):
    """Load and preprocess pollution data for one year."""

    print(f"\nPréparation des données {year}...")

    df = load_ukair_data(year)
    df = normalize_timestamps(df)
    df = clean_pollutant_values(df)
    df = convert_pollutant_units(df)

    print(f"Dimensions : {df.shape}")
    print(
        f"Timestamps : {df['timestamp'].min()} "
        f"→ {df['timestamp'].max()}"
    )

    return df


def main():
    for year in (2024, 2025):
        df = prepare_data(year)

        fig = plot_time_series(df, year)
        plt.close(fig)

    print("\nToutes les séries temporelles ont été générées.")


if __name__ == "__main__":
    main()
