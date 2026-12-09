"""
Prediction interface for the dashboard (Ayoub / P4).

Python usage:
    from machine_learning.predict import predict_pollution
    result = predict_pollution(history_df, horizon=1)

API usage (from project root):
    uvicorn machine_learning.predict:app --port 8000
"""
from datetime import timedelta
from functools import lru_cache
from typing import Dict, List, Optional

import joblib
import pandas as pd

try:                                    # works as a package and as a script
    from .features import MODELS_DIR, build_features, prepare_frame
except ImportError:
    from features import MODELS_DIR, build_features, prepare_frame

UNITS = {"pm25": "Âµg/mÂ³", "pm10": "Âµg/mÂ³", "no2": "Âµg/mÂ³", "o3": "Âµg/mÂ³",
         "so2": "Âµg/mÂ³", "co": "Âµg/mÂ³"}

# US-EPA PM2.5 breakpoints
PM25_LEVELS = [(12.0, "Good"), (35.4, "Moderate"), (55.4, "Unhealthy for sensitive groups"),
               (150.4, "Unhealthy"), (250.4, "Very unhealthy"), (float("inf"), "Hazardous")]


@lru_cache(maxsize=8)
def _load_bundle(target: str, horizon: int) -> dict:
    path = MODELS_DIR / f"best_model_{target}_h{horizon}.joblib"
    if not path.exists():
        raise FileNotFoundError(
            f"No model for target={target}, horizon={horizon}. "
            f"Run: python machine_learning/train.py --target {target} --horizon {horizon}")
    return joblib.load(path)


def air_quality_category(target: str, value: float) -> Optional[str]:
    if target != "pm25":
        return None
    return next(label for limit, label in PM25_LEVELS if value <= limit)


def predict_pollution(history, horizon: int = 1, target: str = "pm25") -> Dict:
    """Predict `target` `horizon` hours after the last row of `history`.

    history: DataFrame or list of dict records, hourly measurements (pollutants +
             weather + 'timestamp'), at least ~30 hours, for ONE station.
    """
    bundle = _load_bundle(target, horizon)
    df = history if isinstance(history, pd.DataFrame) else pd.DataFrame(history)
    df = prepare_frame(df)
    if df["station"].nunique() > 1:
        raise ValueError("Pass the history of a single station.")

    feat, _, _ = build_features(df, target, horizon, training=False)
    row = feat.iloc[[-1]]
    missing = [c for c in bundle["feature_cols"] if c not in row.columns]
    if missing:
        raise ValueError(f"Missing input columns for the model: {missing[:5]}...")
    X = row[bundle["feature_cols"]]
    if X.isna().any(axis=1).iloc[0]:
        raise ValueError("Not enough clean history (need >= 24-30 consecutive hours "
                         "with all pollutants/weather values).")

    value = max(0.0, float(bundle["model"].predict(X)[0]))
    last_ts = pd.Timestamp(row["timestamp"].iloc[0])
    return {
        "target": target,
        "horizon_hours": horizon,
        "prediction": round(value, 2),
        "unit": UNITS.get(target, ""),
        "category": air_quality_category(target, value),
        "based_on": last_ts.isoformat(),
        "forecast_for": (last_ts + timedelta(hours=horizon)).isoformat(),
        "model": bundle["model_name"],
        "model_metrics": {k: round(v, 3) for k, v in bundle["metrics"].items()},
    }


# ---------------------------------------------------------------- FastAPI
try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel

    class PredictRequest(BaseModel):
        history: List[dict]
        horizon: int = 1
        target: str = "pm25"

    app = FastAPI(title="Air Quality Prediction API")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/predict")
    def predict(req: PredictRequest):
        try:
            return predict_pollution(req.history, req.horizon, req.target)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
except ImportError:
    app = None


if __name__ == "__main__":
    from features import load_data
    data = load_data()
    st = data["station"].iloc[0]
    print(predict_pollution(data[data["station"] == st].tail(72), horizon=1))