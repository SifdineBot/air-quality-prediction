import argparse
import sys
import time

from air_quality_api import download_pollution_data
from recent_collector import collect_recent_data
from weather_api import download_weather_data


def collect_historical_data():
    for year in (2024, 2025):
        print(f"\n--- Collecting data for {year} ---", flush=True)
        download_pollution_data(year)
        download_weather_data(year)

    print("\nHistorical collection completed.")


def main():
    parser = argparse.ArgumentParser(
        description="Collect pollution and weather data."
    )

    parser.add_argument(
        "--mode",
        choices=["historical", "recent"],
        default="historical",
        help="Collect historical data or refresh current-year data.",
    )

    parser.add_argument(
        "--repeat-hours",
        type=int,
        help="Repeat recent collection, waiting this many hours between runs.",
    )

    args = parser.parse_args()

    if args.repeat_hours is not None:
        if args.mode != "recent":
            parser.error("--repeat-hours requires --mode recent.")

        if args.repeat_hours < 1:
            parser.error("--repeat-hours must be at least 1.")

    if args.mode == "historical":
        collect_historical_data()
        return 0

    while True:
        result = collect_recent_data()

        if args.repeat_hours is None:
            return result

        print(
            f"\nNext refresh in {args.repeat_hours} hours. "
            "Press Ctrl+C to stop.",
            flush=True,
        )
        time.sleep(args.repeat_hours * 3600)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nAutomatic collection stopped.")
        sys.exit(0)
        