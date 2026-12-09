"""Exploratory Data Analysis. Run: python machine_learning/eda.py"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from features import (POLLUTANTS, REPORTS_DIR, WEATHER, build_features,
                      load_data)

OUT = REPORTS_DIR / "eda"


def main(target: str, horizon: int):
    OUT.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    df = load_data()
    cols = [c for c in POLLUTANTS + WEATHER if c in df.columns]

    # 1. Overview
    print("Shape:", df.shape)
    print("Period:", df["timestamp"].min(), "->", df["timestamp"].max())
    print("Stations:", df["station"].nunique())
    desc = df[cols].describe().T
    print(desc)
    desc.to_csv(OUT / "describe.csv")

    # 2. Missing values
    miss = (df[cols].isna().mean() * 100).sort_values(ascending=False)
    print("\nMissing values (%):\n", miss.round(2))
    plt.figure(figsize=(8, 4))
    miss.plot(kind="bar", color="tomato")
    plt.ylabel("% missing"); plt.title("Missing values per column")
    plt.tight_layout(); plt.savefig(OUT / "missing.png", dpi=130); plt.close()

    # 3. Distributions
    df[cols].hist(bins=40, figsize=(14, 9), color="steelblue")
    plt.suptitle("Distributions"); plt.tight_layout()
    plt.savefig(OUT / "distributions.png", dpi=130); plt.close()

    # 4. Correlation heatmap
    plt.figure(figsize=(10, 8))
    sns.heatmap(df[cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0)
    plt.title("Correlation matrix")
    plt.tight_layout(); plt.savefig(OUT / "correlation.png", dpi=130); plt.close()

    # 5. Target time series + seasonality
    s = df.set_index("timestamp")[target]
    plt.figure(figsize=(14, 4))
    s.resample("D").mean().plot()
    plt.title(f"{target} daily mean"); plt.ylabel(target)
    plt.tight_layout(); plt.savefig(OUT / "timeseries.png", dpi=130); plt.close()

    fig, ax = plt.subplots(1, 2, figsize=(13, 4))
    s.groupby(s.index.hour).mean().plot(ax=ax[0], marker="o", title=f"{target} by hour of day")
    s.groupby(s.index.dayofweek).mean().plot(ax=ax[1], marker="o", title=f"{target} by day of week")
    plt.tight_layout(); plt.savefig(OUT / "seasonality.png", dpi=130); plt.close()

    # 6. Engineered features vs future target
    feat, feature_cols, tcol = build_features(df, target, horizon, training=True)
    corr = feat[feature_cols].corrwith(feat[tcol]).drop(labels=[target], errors="ignore")
    top = corr.reindex(corr.abs().sort_values(ascending=False).index).head(20)
    print(f"\nTop 20 features correlated with {tcol}:\n", top.round(3))
    plt.figure(figsize=(8, 7))
    top[::-1].plot(kind="barh", color="seagreen")
    plt.title(f"Top correlations with {tcol}")
    plt.tight_layout(); plt.savefig(OUT / "feature_correlation.png", dpi=130); plt.close()
    top.to_csv(OUT / "top_features.csv")
    print(f"\nFigures saved in {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="pm25")
    ap.add_argument("--horizon", type=int, default=1)
    a = ap.parse_args()
    main(a.target, a.horizon)