
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# ============================================================
# CONFIGURATION
# ============================================================

POLLUTANTS = [
    "co",
    "pm10",
    "no2",
    "o3",
    "pm25",
    "so2",
]

POLLUTANT_LABELS = {
    "co": "CO",
    "pm10": "PM10",
    "no2": "NO2",
    "o3": "O3",
    "pm25": "PM2.5",
    "so2": "SO2",
}

UNIT_SUFFIX = "_ugm3"

FIGURES_DIR = Path("reports/figures")

sns.set_theme(
    style="whitegrid",
    palette="deep",
    context="notebook",
)

def plot_histograms(df: pd.DataFrame, year: int):
    """
    Génère et sauvegarde les histogrammes des six polluants.

    Les valeurs manquantes sont ignorées.
    Le DataFrame original n'est pas modifié.
    """

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(3, 2, figsize=(14, 12))
    axes = axes.flatten()

    for ax, pollutant in zip(axes, POLLUTANTS):
        column = f"{pollutant}{UNIT_SUFFIX}"

        if column not in df.columns:
            ax.set_title(f"{POLLUTANT_LABELS[pollutant]} — colonne absente")
            ax.axis("off")
            continue

        values = pd.to_numeric(df[column], errors="coerce").dropna()

        if values.empty:
            ax.set_title(f"{POLLUTANT_LABELS[pollutant]} — aucune donnée")
            ax.axis("off")
            continue

        sns.histplot(
            values,
            bins=40,
            kde=False,
            ax=ax,
        )

        ax.set_title(f"Distribution de {POLLUTANT_LABELS[pollutant]}")
        ax.set_xlabel("Concentration (µg/m³)")
        ax.set_ylabel("Fréquence")

    fig.suptitle(
        f"Distribution des polluants atmosphériques — {year}",
        fontsize=16,
        fontweight="bold",
    )

    fig.tight_layout()

    output_path = FIGURES_DIR / f"histograms_{year}.png"

    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight",
    )

    print(f"Histogrammes sauvegardés : {output_path}")

    return fig

def plot_time_series(df: pd.DataFrame, year: int):
    """
    Generate hourly time series for the six air pollutants.

    Missing values are preserved as gaps.
    The original DataFrame is not modified.
    """

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    if "timestamp" not in df.columns:
        raise KeyError("Missing column: timestamp")

    data = df.copy()

    data["timestamp"] = pd.to_datetime(
        data["timestamp"],
        errors="raise",
    )

    data = data.sort_values("timestamp")

    fig, axes = plt.subplots(
        3,
        2,
        figsize=(18, 13),
        sharex=True,
    )

    axes = axes.flatten()

    for ax, pollutant in zip(axes, POLLUTANTS):

        column = f"{pollutant}{UNIT_SUFFIX}"

        if column not in data.columns:
            ax.set_title(
                f"{POLLUTANT_LABELS[pollutant]} — colonne absente"
            )
            ax.axis("off")
            continue

        values = pd.to_numeric(
            data[column],
            errors="coerce",
        )

        ax.plot(
            data["timestamp"],
            values,
            linewidth=0.5,
            alpha=0.8,
        )

        ax.set_title(
            f"Évolution horaire — {POLLUTANT_LABELS[pollutant]}"
        )

        ax.set_ylabel("Concentration (µg/m³)")
        ax.set_xlabel("Date")
        ax.grid(True, alpha=0.3)

    fig.suptitle(
        f"Évolution temporelle des polluants atmosphériques — {year}",
        fontsize=16,
        fontweight="bold",
    )

    fig.tight_layout()

    output_path = FIGURES_DIR / f"time_series_{year}.png"

    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight",
    )

    print(f"Séries temporelles sauvegardées : {output_path}")

    return fig
