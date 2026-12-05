# Interface Contracts (Draft — Week 1)

This document defines the shared data contracts between modules so **Elmahdi (P1)**, **Mouatassem (P2)**, **Amine (P3)**, and **Ayoub (P4)** can develop in parallel.

---

## 1. PostgreSQL Schema Contract (P2 + P4)

### `stations`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `station_id` | `VARCHAR` (PK) | Unique station/zone identifier |
| `zone_name` | `VARCHAR` | Human-readable district/zone name |
| `latitude` | `FLOAT` | For Folium map |
| `longitude` | `FLOAT` | For Folium map |

### `measurements`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | `SERIAL` (PK) | Auto-increment |
| `station_id` | `VARCHAR` (FK) | References `stations.station_id` |
| `timestamp` | `TIMESTAMP` | UTC hourly timestamp |
| `pm25` | `FLOAT` | µg/m³ |
| `pm10` | `FLOAT` | µg/m³ |
| `no2` | `FLOAT` | µg/m³ |
| `o3` | `FLOAT` | µg/m³ |
| `co` | `FLOAT` | mg/m³ or µg/m³ (document unit) |
| `so2` | `FLOAT` | µg/m³ (nullable) |
| `temperature` | `FLOAT` | °C |
| `humidity` | `FLOAT` | % |
| `wind_speed` | `FLOAT` | m/s |
| `wind_direction` | `FLOAT` | degrees |
| `pressure` | `FLOAT` | hPa |
| `precipitation` | `FLOAT` | mm |

### `predictions`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | `SERIAL` (PK) | Auto-increment |
| `station_id` | `VARCHAR` (FK) | References `stations.station_id` |
| `target_timestamp` | `TIMESTAMP` | Forecasted hour (1h–24h ahead) |
| `pm25_pred` | `FLOAT` | Predicted PM2.5 |
| `pm10_pred` | `FLOAT` | Predicted PM10 |
| `no2_pred` | `FLOAT` | Predicted NO2 |
| `model_name` | `VARCHAR` | e.g., `xgboost_v1` |
| `created_at` | `TIMESTAMP` | Prediction generation time |

---

## 2. ML Prediction Interface Contract (P3 + P4)

`machine_learning/` should expose a callable function (or FastAPI endpoint) returning predictions for a given station and horizon:

```python
def predict_air_quality(station_id: str, horizon_hours: int = 24) -> list[dict]:
    """Return hourly forecasts with keys: target_timestamp, pm25_pred, pm10_pred, no2_pred."""
```
