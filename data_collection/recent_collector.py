import logging
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from air_quality_api import download_pollution_data
from weather_api import download_weather_data


MAX_ATTEMPTS = 3
RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def configure_logging():
    project_root = Path(__file__).resolve().parents[1]
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                log_dir / "collection.log",
                encoding="utf-8",
            ),
        ],
    )


def collect_with_retries(label, download_function, year):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        logging.info(
            "%s: attempt %s/%s", label, attempt, MAX_ATTEMPTS
        )

        try:
            output_file = download_function(year)
            logging.info("%s saved successfully: %s", label, output_file)
            return True

        except requests.RequestException as error:
            response = error.response
            status = response.status_code if response is not None else None

            retryable = (
                isinstance(error, (requests.Timeout, requests.ConnectionError))
                or status in RETRYABLE_STATUS_CODES
            )

            logging.warning("%s request failed: %s", label, error)

            if not retryable or attempt == MAX_ATTEMPTS:
                logging.error("%s collection failed.", label)
                return False

            delay = 5 * attempt

            if response is not None:
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    delay = max(delay, int(retry_after))

            logging.info("Retrying %s in %s seconds.", label, delay)
            time.sleep(delay)

        except (ValueError, OSError) as error:
            logging.error("%s validation or file error: %s", label, error)
            return False

    return False


def collect_recent_data():
    configure_logging()

    # Use yesterday's year to handle January 1 correctly.
    collection_year = (
        datetime.now(timezone.utc) - timedelta(days=1)
    ).year

    logging.info("Starting collection for year: %s", collection_year)

    pollution_ok = collect_with_retries(
        "Pollution", download_pollution_data, collection_year
    )
    weather_ok = collect_with_retries(
        "Weather", download_weather_data, collection_year
    )

    if pollution_ok and weather_ok:
        logging.info("Recent collection completed successfully.")
        return 0

    logging.error("Collection incomplete. Check logs/collection.log.")
    return 1


if __name__ == "__main__":
    sys.exit(collect_recent_data())

    