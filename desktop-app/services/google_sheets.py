import csv
import json
from pathlib import Path
from urllib.request import urlopen

from config import GOOGLE_APPS_SCRIPT_URL


COLUMN_ALIASES = {
    "time": "timestamp",
    "datetime": "timestamp",
    "date_time": "timestamp",

    "indoor_temp_c": "indoor_temperature",
    "indoor_temp": "indoor_temperature",
    "indoor_temperature_c": "indoor_temperature",

    "indoor_humidity_pct": "indoor_humidity",
    "indoor_hum": "indoor_humidity",

    "outdoor_temp_c": "outdoor_temperature",
    "outdoor_temp": "outdoor_temperature",
    "outdoor_temperature_c": "outdoor_temperature",

    "outdoor_humidity_pct": "outdoor_humidity",
    "outdoor_hum": "outdoor_humidity",

    "status": "outdoor_status",
}


def clean_name(name):

    return (
        str(name)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("%", "")
    )


def normalize_row(row):

    result = {}

    for key, value in row.items():

        cleaned_key = clean_name(key)

        cleaned_key = COLUMN_ALIASES.get(
            cleaned_key,
            cleaned_key
        )

        result[cleaned_key] = value

    return result


def convert_number(value):

    try:
        return float(value)

    except (TypeError, ValueError):
        return None


def prepare_rows(rows):

    prepared = []

    for row in rows:

        row = normalize_row(row)

        for column in [
            "indoor_temperature",
            "indoor_humidity",
            "outdoor_temperature",
            "outdoor_humidity",
        ]:

            if column in row:

                row[column] = convert_number(
                    row[column]
                )

        prepared.append(row)

    return prepared


# ============================================================
# GOOGLE APPS SCRIPT
# ============================================================

def load_google_data():

    with urlopen(
        GOOGLE_APPS_SCRIPT_URL,
        timeout=15
    ) as response:

        raw_data = response.read().decode(
            "utf-8"
        )

    result = json.loads(
        raw_data
    )

    if isinstance(result, list):

        rows = result

    elif isinstance(result, dict):

        rows = (
            result.get("rows")
            or result.get("data")
            or result.get("records")
        )

        if rows is None:

            raise ValueError(
                "Apps Script returned no rows."
            )

    else:

        raise ValueError(
            "Unknown Apps Script response."
        )

    return prepare_rows(
        rows
    )


# ============================================================
# LOCAL CSV
# ============================================================

def load_sample_data(sample_file):

    rows = []

    with open(
        sample_file,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(
            file
        )

        for row in reader:

            rows.append(
                row
            )

    return prepare_rows(
        rows
    )


# ============================================================
# MAIN LOADER
# ============================================================

def load_environment_data(
    sample_file
):

    if GOOGLE_APPS_SCRIPT_URL.strip():

        try:

            rows = load_google_data()

            return (
                rows,
                "Google Sheets",
                "Live environmental data connected."
            )

        except Exception as error:

            print(
                "Google error:",
                error
            )

            rows = load_sample_data(
                sample_file
            )

            return (
                rows,
                "Sample Data",
                "Google connection failed. "
                "Using sample data."
            )

    rows = load_sample_data(
        sample_file
    )

    return (
        rows,
        "Sample Data",
        "Using sample data. "
        "Google Sheets can be connected next."
    )