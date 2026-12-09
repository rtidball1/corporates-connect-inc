"""Download 2027 public holidays and write them to db/data."""

import csv
from datetime import date
from pathlib import Path

import requests


DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "public_holidays.csv"


def download_holidays(country):
    url = f"https://date.nager.at/api/v3/PublicHolidays/2027/{country}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for country in ("CA", "US"):
        holidays = download_holidays(country)
        for holiday in holidays:
            province_or_state = ""
            if holiday.get("counties"):
                province_or_state = ", ".join(holiday["counties"])
            rows.append(
                {
                    "holiday_date": holiday["date"],
                    "name": holiday["name"],
                    "country": country,
                    "province_or_state": province_or_state,
                }
            )

    with open(DATA_FILE, "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["holiday_date", "name", "country", "province_or_state"],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} public holidays")


if __name__ == "__main__":
    main()
