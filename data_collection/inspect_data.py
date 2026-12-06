import argparse
import csv
import math
import re
from datetime import datetime
from pathlib import Path


COLUMNS = {
    "PM2.5": "PM<sub>2.5</sub> particulate matter (Hourly measured)",
    "PM10": "PM<sub>10</sub> particulate matter (Hourly measured)",
    "NO2": "Nitrogen dioxide",
    "O3": "Ozone",
    "CO": "Carbon monoxide",
    "SO2": "Sulphur dioxide",
}


def is_measurement(value):
    try:
        return math.isfinite(float(value))
    except (ValueError, TypeError):
        return False


def inspect_data(year):
    file_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "raw" / f"MY1_{year}.csv"
    )

    with file_path.open(encoding="utf-8-sig", newline="") as file:
        for _ in range(4):
            next(file)

        reader = csv.DictReader(file)

        for column in ["Date", "time", *COLUMNS.values()]:
            if column not in (reader.fieldnames or []):
                raise ValueError(f"Column not found: {column}")

        rows = [
            row for row in reader
            if re.fullmatch(r"\d{2}-\d{2}-\d{4}", row.get("Date") or "")
        ]

    if not rows:
        raise ValueError("No measurement rows found.")

    print(f"File: {file_path.name}")
    print(f"Total hourly rows: {len(rows)}")
    print("Latest times below use UK-AIR's GMT hour-ending labels.\n")

    for pollutant, column in COLUMNS.items():
        valid_rows = [
            row for row in rows if is_measurement(row[column])
        ]

        missing = len(rows) - len(valid_rows)
        percentage = missing / len(rows) * 100
        print(f"{pollutant}: {missing} missing ({percentage:.1f}%)")

        if valid_rows:
            latest = max(
                valid_rows,
                key=lambda row: (
                    datetime.strptime(row["Date"], "%d-%m-%Y"),
                    row["time"],
                ),
            )
            print(f"  Latest available: {latest['Date']} {latest['time']}")
        else:
            print("  No numeric measurements available.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect pollution data.")
    parser.add_argument("--year", type=int, required=True)
    args = parser.parse_args()

    inspect_data(args.year)
    