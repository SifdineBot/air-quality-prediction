import csv
import math
import re
from pathlib import Path

file_path = (
    Path(__file__).resolve().parents[1]
    / "data" / "raw" / "MY1_2025.csv"
)

columns = {
    "PM2.5": "PM<sub>2.5</sub> particulate matter (Hourly measured)",
    "PM10": "PM<sub>10</sub> particulate matter (Hourly measured)",
    "NO2": "Nitrogen dioxide",
    "O3": "Ozone",
    "CO": "Carbon monoxide",
    "SO2": "Sulphur dioxide",
}

with file_path.open(encoding="utf-8-sig", newline="") as file:
    # Skip the four metadata lines before the CSV header.
    for _ in range(4):
        next(file)

    reader = csv.DictReader(file)

    for column in columns.values():
        if column not in (reader.fieldnames or []):
            raise ValueError(f"Column not found: {column}")

    # Count only rows containing a measurement date.
    rows = [
        row for row in reader
        if re.fullmatch(r"\d{2}-\d{2}-\d{4}", row.get("Date") or "")
    ]

if not rows:
    raise ValueError("No measurement rows found.")

print(f"Total hourly rows: {len(rows)}\n")

for pollutant, column in columns.items():
    missing = 0

    for row in rows:
        try:
            if not math.isfinite(float(row[column])):
                missing += 1
        except (ValueError, TypeError):
            missing += 1

    percentage = missing / len(rows) * 100
    print(f"{pollutant}: {missing} missing ({percentage:.1f}%)")
