"""End-to-end integration tests for data -> ML -> dashboard pipeline (AQ-46)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
for p in (str(PROJECT_ROOT), str(DASHBOARD_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from components.data_loader import load_ml_predictions, load_stations_and_measurements
from components.metrics import DEFAULT_THRESHOLDS, detect_current_alerts, detect_forecast_alerts


class IntegrationTests(unittest.TestCase):
    def test_load_real_processed_dataset(self):
        stations_df, meas_df, source_label = load_stations_and_measurements(tail_hours=720)
        self.assertFalse(stations_df.empty)
        self.assertIn("MY1", stations_df["station_id"].values)
        self.assertGreaterEqual(len(meas_df), 72)
        self.assertIn("PySpark", source_label)
        for col in ("timestamp", "pm25", "pm10", "no2", "o3", "co", "temperature"):
            self.assertIn(col, meas_df.columns)

    def test_ml_forecast_and_alerts_end_to_end(self):
        _, meas_df, _ = load_stations_and_measurements(tail_hours=720)
        zone_df = meas_df[meas_df["station_id"] == "MY1"]
        pred_df, forecast_source, model_info = load_ml_predictions(zone_df, "MY1", horizon_hours=24)
        self.assertEqual(forecast_source, "Trained ML Models")
        self.assertFalse(pred_df.empty)
        self.assertTrue(len(model_info) >= 3)

        cur_alerts = detect_current_alerts(zone_df, DEFAULT_THRESHOLDS)
        fc_alerts = detect_forecast_alerts(pred_df, "London — Marylebone Road", DEFAULT_THRESHOLDS)
        self.assertIsNotNone(cur_alerts)
        self.assertIsNotNone(fc_alerts)


if __name__ == "__main__":
    unittest.main()
