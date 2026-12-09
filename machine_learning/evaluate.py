"""Evaluate saved model. Run: python machine_learning/evaluate.py --target pm25 --horizon 1"""
import argparse

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from features import (MODELS_DIR, REPORTS_DIR, build_features, load_data,
                      regression_metrics)


def main(target, horizon):
    bundle = joblib.load(MODELS_DIR / f"best_model_{target}_h{horizon}.joblib")
    model, cols = bundle["model"], bundle["feature_cols"]

    feat, _, tcol = build_features(load_data(), target, horizon, training=True)
    test = feat[feat["timestamp"] >= bundle["test_start"]]
    y, pred = test[tcol].values, model.predict(test[cols])

    m = regression_metrics(y, pred)
    print(f"Model: {bundle['model_name']}  |  target: {tcol}")
    print({k: round(v, 3) for k, v in m.items()})

    out = REPORTS_DIR / "evaluation"
    out.mkdir(parents=True, exist_ok=True)

    # Predicted vs actual (time)
    n = min(500, len(test))
    plt.figure(figsize=(14, 4))
    plt.plot(test["timestamp"].values[:n], y[:n], label="Actual")
    plt.plot(test["timestamp"].values[:n], pred[:n], label="Predicted", alpha=.8)
    plt.legend(); plt.title(f"{tcol}: actual vs predicted")
    plt.tight_layout(); plt.savefig(out / "pred_vs_actual.png", dpi=130); plt.close()

    # Scatter
    plt.figure(figsize=(5, 5))
    plt.scatter(y, pred, s=6, alpha=.4)
    lim = [min(y.min(), pred.min()), max(y.max(), pred.max())]
    plt.plot(lim, lim, "r--"); plt.xlabel("Actual"); plt.ylabel("Predicted")
    plt.tight_layout(); plt.savefig(out / "scatter.png", dpi=130); plt.close()

    # Residuals
    plt.figure(figsize=(7, 4))
    plt.hist(y - pred, bins=50, color="slategray")
    plt.title("Residuals"); plt.tight_layout()
    plt.savefig(out / "residuals.png", dpi=130); plt.close()

    # Feature importance
    est = model.named_steps["model"] if hasattr(model, "named_steps") else model
    imp = None
    if hasattr(est, "feature_importances_"):
        imp = pd.Series(est.feature_importances_, index=cols)
    elif hasattr(est, "coef_"):
        imp = pd.Series(np.abs(est.coef_), index=cols)
    if imp is not None:
        top = imp.sort_values().tail(20)
        plt.figure(figsize=(8, 7)); top.plot(kind="barh")
        plt.title("Top 20 feature importances")
        plt.tight_layout(); plt.savefig(out / "feature_importance.png", dpi=130); plt.close()
        imp.sort_values(ascending=False).to_csv(out / "feature_importance.csv")
    print(f"Plots saved in {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="pm25")
    ap.add_argument("--horizon", type=int, default=1)
    a = ap.parse_args()
    main(a.target, a.horizon)