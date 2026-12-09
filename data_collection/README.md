# Data Collection — Person 1

Collect raw pollution and weather data for London Marylebone Road.

## Sources

- Pollution: UK-AIR / Defra, Marylebone Road, file identifier MY1.
  https://uk-air.defra.gov.uk/data/flat_files?site_id=MY1
- Weather: Open-Meteo Historical Weather API.
  https://open-meteo.com/en/docs/historical-weather-api

Pollution comes from station measurements. Weather comes from gridded
models and reanalysis, not a sensor at the pollution station.

Follow each provider's attribution and reuse requirements.

## Installation

Use Python 3.12. Run commands from the repository root.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r data_collection/requirements.txt
```

Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r data_collection/requirements.txt
```

The commands below use Windows paths. On Linux, replace
`.\.venv\Scripts\python.exe` with `.venv/bin/python`.

## Usage

Download historical pollution and weather for 2024–2025:

```powershell
.\.venv\Scripts\python.exe data_collection/collector.py --mode historical
```

Refresh recent pollution and weather once:

```powershell
.\.venv\Scripts\python.exe data_collection/collector.py --mode recent
```

Repeat recent collection, waiting 24 hours after each run:

```powershell
.\.venv\Scripts\python.exe data_collection/collector.py --mode recent --repeat-hours 24
```

The repeat option requires the process and hosting machine to remain
running. Stop it with Ctrl+C. It does not restart after a reboot.

Recent mode selects the year containing yesterday in UTC. On January 1,
it refreshes the previous year.

Inspect a downloaded pollution file:

```powershell
.\.venv\Scripts\python.exe data_collection/inspect_data.py --year 2025
```

## Output files

Files are saved in `data/raw/`:

- `MY1_<year>.csv`: original pollution response.
- `weather_MY1_<year>.json`: original weather response.

Each download replaces that year's file.
Raw files are excluded from Git; regenerate them using the commands above.

## Handoff to Person 2

### Pollution CSV

- Skip the four metadata lines before reading the CSV header.
- Ignore nonmeasurement rows when parsing.
- Pollutants: PM2.5, PM10, NO2, O3, CO and SO2.
- Preserve provider units and validation-status columns.
- CO uses mg/m³; the other five pollutants use µg/m³.
- Dates use DD-MM-YYYY.
- Times are GMT, labelled by the end of the averaging hour.
- `05-12-2026 24:00` means `2026-12-06 00:00` GMT.
- Acquisition preserves missing values without filling them.

### Weather JSON

- `hourly.time` contains UTC timestamps.
- Weather arrays correspond by index to `hourly.time`.
- `hourly_units` records the units.
- Variables: temperature, relative humidity, wind speed, wind direction,
  surface pressure and precipitation.
- Requested units: °C, %, m/s, degrees, hPa and mm.
- Returned coordinates identify the selected weather grid location.

Pollution hourly averages, instantaneous weather variables and hourly
precipitation totals have different time meanings. Check these meanings
before joining the datasets.

Person 2 handles cleaning, unit conversions, timestamp alignment,
merging, Spark processing and database storage.

## Availability

UK-AIR annual CSV files are updated daily. Recent mode refreshes the
whole selected-year file rather than downloading only new rows.

Weather is requested from January 1 of the selected year through
yesterday, or December 31 if the selected year is already complete.

Availability depends on the providers. This is a daily-refresh pipeline,
not a guaranteed live monitoring feed.

## Logging and failures

Recent mode writes messages to `logs/collection.log`.
Keep `logs/` excluded in `.gitignore`.

Recent collection:
- Attempts pollution and weather independently.
- Makes up to three attempts for temporary request failures.
- Logs validation and file errors.
- Returns exit code 0 when both sources succeed, or 1 otherwise.

Repeat mode waits for the next cycle even if a collection run fails.
Historical mode does not currently use the recent retry wrapper.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s data_collection -p test_collection.py -v
```

Six automated tests passed locally:
- Timeout followed by success.
- Stop after three timeouts.
- No retry for HTTP 404.
- Weather still runs when pollution fails.
- Repeat loop continues after a failed run.
- January 1 selects the previous year.

Tests simulate requests and waiting; they do not download data.
Actual 2024–2025 and recent-data downloads were also tested manually.
A full 24-hour unattended deployment has not been tested.

