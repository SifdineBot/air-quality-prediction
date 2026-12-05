# Urban Air Quality Monitoring & Prediction

Intelligent Big Data & AI platform for monitoring urban air quality (`PM2.5`, `PM10`, `NO2`, `O3`, `CO`, `SO2`), forecasting pollution levels (1h–24h horizon), and triggering threshold-based alerts.

## Team & Responsibilities

| Member | Role | Directory | Main Stack |
| :--- | :--- | :--- | :--- |
| **Elmahdi** (P1) | Data Engineering — Collection & Acquisition | `data_collection/` | Python, Requests, REST APIs, Pandas |
| **Mouatassem** (P2) | Big Data Engineering — Processing & Storage | `big_data/` | PySpark, PostgreSQL, SQL, Pandas |
| **Amine** (P3) | Machine Learning — Analysis & Prediction | `machine_learning/` | Scikit-learn, XGBoost, Matplotlib/Seaborn |
| **Ayoub** (P4) | Dashboard, Visualization & Integration | `dashboard/` | Streamlit, Plotly, Folium, Python |

## Repository Structure

```text
air-quality-prediction/
├── data/
│   ├── raw/                  # Raw JSON/CSV from APIs (gitignored)
│   ├── processed/            # Cleaned ML-ready datasets (gitignored)
│   └── README.md
├── data_collection/          # Elmahdi (P1)
│   ├── air_quality_api.py
│   ├── weather_api.py
│   └── collector.py
├── big_data/                 # Mouatassem (P2)
│   ├── preprocessing.py
│   ├── spark_pipeline.py
│   └── database.py
├── machine_learning/         # Amine (P3)
│   ├── eda.py
│   ├── train.py
│   ├── evaluate.py
│   └── models/
├── dashboard/                # Ayoub (P4)
│   ├── app.py
│   ├── pages/
│   └── components/
├── docs/
│   ├── architecture/
│   └── report/
├── requirements.txt
└── README.md
```

## Quick Start

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the starter dashboard (uses mock data until DB & ML modules are connected):**
   ```bash
   streamlit run dashboard/app.py
   ```
