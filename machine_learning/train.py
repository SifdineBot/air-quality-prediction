"""Train & compare models. Run: python machine_learning/train.py --target pm25 --horizon 1 [--tune]"""
import argparse
from datetime import datetime

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from features import (MODELS_DIR, REPORTS_DIR, build_features, load_data,
                      regression_metrics, time_split)

try:
    from xgboost import XGBRegressor
except ImportError:
    XGBRegressor = None


def get_models():
    models = {
        "LinearRegression": (Pipeline([("scale", StandardScaler()),
                                       ("model", LinearRegression())]), None),
        "RandomForest": (RandomForestRegressor(n_estimators=200, n_jobs=-1, random_state=42),
                         {"n_estimators": [100, 200, 400],
                          "max_depth": [8, 12, 20, None],
                          "min_samples_leaf": [1, 2, 5],
                          "max_features": ["sqrt", 0.5, 1.0]}),
    }
    if XGBRegressor is not None:
        models["XGBoost"] = (XGBRegressor(n_estimators=300, learning_rate=0.05, max_depth=6,
                                          subsample=0.8, colsample_bytree=0.8,
                                          random_state=42, n_jobs=-1),
                             {"n_estimators": [200, 400, 600],
                              "learning_rate": [0.01, 0.03, 0.05, 0.1],
                              "max_depth": [3, 5, 7, 9],
                              "subsample": [0.7, 0.85, 1.0],
                              "colsample_bytree": [0.7, 0.85, 1.0]})
    return models


def main(target, horizon, tune, data_path):
    MODELS_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)

    df = load_data(data_path) if data_path else load_data()
    feat, feature_cols, tcol = build_features(df, target, horizon, training=True)
    train, test, cutoff = time_split(feat)
    X_tr, y_tr = train[feature_cols], train[tcol]
    X_te, y_te = test[feature_cols], test[tcol]
    print(f"Train: {len(train)} rows | Test: {len(test)} rows | split at {cutoff}")

    results, fitted = [], {}

    # Naive baseline: "pollution in h hours = pollution now"
    base = regression_metrics(y_te, test[target])
    results.append({"model": "Baseline (persistence)", **base})

    for name, (est, grid) in get_models().items():
        print(f"\n>> Training {name}")
        if tune and grid:
            search = RandomizedSearchCV(
                est, grid, n_iter=12, cv=TimeSeriesSplit(n_splits=3),
                scoring="neg_root_mean_squared_error", random_state=42, n_jobs=-1)
            search.fit(X_tr, y_tr)
            est = search.best_estimator_
            print("Best params:", search.best_params_)
        else:
            est.fit(X_tr, y_tr)
        m = regression_metrics(y_te, est.predict(X_te))
        results.append({"model": name, **m})
        fitted[name] = (est, m)
        print(m)

    res = pd.DataFrame(results).sort_values("RMSE")
    print("\n=== Model comparison (test set) ===\n", res.round(3).to_string(index=False))
    res.to_csv(REPORTS_DIR / f"results_{target}_h{horizon}.csv", index=False)

    best_name = min(fitted, key=lambda k: fitted[k][1]["RMSE"])
    best_model, best_metrics = fitted[best_name]
    bundle = {
        "model": best_model, "model_name": best_name,
        "feature_cols": feature_cols, "target": target, "horizon": horizon,
        "metrics": best_metrics, "test_start": cutoff,
        "trained_at": datetime.now().isoformat(timespec="seconds"),
    }
    path = MODELS_DIR / f"best_model_{target}_h{horizon}.joblib"
    joblib.dump(bundle, path)
    print(f"\nBest model: {best_name} -> saved to {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="pm25")
    ap.add_argument("--horizon", type=int, default=1, help="hours ahead (1-24)")
    ap.add_argument("--tune", action="store_true", help="hyperparameter search")
    ap.add_argument("--data", default=None)
    a = ap.parse_args()
    main(a.target, a.horizon, a.tune, a.data)