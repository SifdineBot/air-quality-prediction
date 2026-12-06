"""Air quality API client (Personne 1 — Elmahdi)."""

from pathlib import Path

import requests


def download_pollution_data(year: int) -> Path:
    url = (
        "https://uk-air.defra.gov.uk/datastore/"
        f"data_files/site_data/MY1_{year}.csv"
    )

    project_root = Path(__file__).resolve().parents[1]
    output_dir = project_root / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"MY1_{year}.csv"

    print(f"Downloading Marylebone Road data for {year}...", flush=True)

    response = requests.get(url, timeout=(15, 120))
    response.raise_for_status()
    output_file.write_bytes(response.content)

    print(f"Saved: {output_file}")
    print(f"Downloaded: {len(response.content):,} bytes")

    return output_file


if __name__ == "__main__":
    download_pollution_data(2025)