from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests


WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "surface_pressure",
    "precipitation",
]


def download_weather_data(year: int) -> Path:
    yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)

    start_date = date(year, 1, 1)
    end_date = min(date(year, 12, 31), yesterday)

    if start_date > end_date:
        raise ValueError("The requested year has no completed UTC days yet.")

    url = "https://archive-api.open-meteo.com/v1/archive"

    params = {
        "latitude": 51.522530,
        "longitude": -0.154611,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "hourly": ",".join(WEATHER_VARIABLES),
        "timezone": "UTC",
        "temperature_unit": "celsius",
        "wind_speed_unit": "ms",
        "precipitation_unit": "mm",
    }

    project_root = Path(__file__).resolve().parents[1]
    output_dir = project_root / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"weather_MY1_{year}.json"

    print(
        f"\nDownloading weather: {start_date} to {end_date}...",
        flush=True,
    )

    response = requests.get(url, params=params, timeout=(15, 120))
    response.raise_for_status()

    data = response.json()

    if data.get("error"):
        raise ValueError(f"API error: {data.get('reason')}")

    hourly = data.get("hourly", {})
    timestamps = hourly.get("time", [])
    expected_hours = ((end_date - start_date).days + 1) * 24

    if len(timestamps) != expected_hours:
        raise ValueError(
            f"Expected {expected_hours} hours, received {len(timestamps)}."
        )

    for variable in WEATHER_VARIABLES:
        if len(hourly.get(variable, [])) != len(timestamps):
            raise ValueError(f"Missing or incomplete variable: {variable}")

    # Preserve the original API response.
    output_file.write_bytes(response.content)

    print(f"Saved: {output_file}")
    print(f"Total hourly records: {len(timestamps)}")
    print(f"Last returned timestamp: {timestamps[-1]} UTC")

    for variable in WEATHER_VARIABLES:
        missing = sum(value is None for value in hourly[variable])
        print(f"{variable}: {missing} missing")

    return output_file


if __name__ == "__main__":
    for year in (2024, 2025):
        download_weather_data(year)
        