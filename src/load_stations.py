"""Load the BNetzA charging station register robustly into SQLite.

Creates two tables in data/charging.db:
- stations:      one row per charging station (Ladeeinrichtung)
- charge_points: one row per charging point (up to 6 per station in the raw file)
"""

import io
import sqlite3
import sys
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
DB_PATH = "data/charging.db"
HEADER_START = "Ladeeinrichtungs-ID"  # first column name; used to find the header row
MAX_POINTS = 6  # the raw file has columns for up to 6 charging points per station

# Raw German column names -> English names used in this project
STATION_COLUMNS = {
    "Ladeeinrichtungs-ID": "station_id",
    "Betreiber": "operator",
    "Status": "status",
    "Art der Ladeeinrichtung": "station_type",
    "Anzahl Ladepunkte": "n_points",
    "Nennleistung Ladeeinrichtung [kW]": "power_kw",
    "Inbetriebnahmedatum": "commissioned",
    "Straße": "street",
    "Hausnummer": "house_number",
    "Postleitzahl": "postcode",
    "Ort": "city",
    "Kreis/kreisfreie Stadt": "district",
    "Bundesland": "state",
    "Breitengrad": "lat",
    "Längengrad": "lon",
    "Informationen zum Parkraum": "parking",
    "Bezahlsysteme": "payment",
    "Öffnungszeiten": "opening_hours",
}
POINT_COLUMNS = {"Steckertypen": "plug_types", "Nennleistung Stecker": "power_kw", "EVSE-ID": "evse_id"}


def newest_raw_file():
    """The register is published regularly; use the newest file (the date is in the file name)."""
    files = sorted(RAW_DIR.glob("Ladesaeulenregister_BNetzA_*.csv"))
    if not files:
        sys.exit(f"No register file found in {RAW_DIR}")
    return files[-1]


def read_text(path):
    """Decode the file: UTF-8 if possible, otherwise Latin-1 (used by the 2026 files)."""
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"


def german_number(series):
    """'48,442398' -> 48.442398; empty or invalid -> NaN."""
    return pd.to_numeric(series.str.replace(",", ".", regex=False).str.strip(), errors="coerce")


path = newest_raw_file()
text, encoding = read_text(path)
lines = text.splitlines()

# Find the header row instead of assuming a fixed number of information lines
header_index = next((i for i, line in enumerate(lines) if line.startswith(HEADER_START)), None)
if header_index is None:
    sys.exit(f"Header row starting with '{HEADER_START}' not found: the file format has changed")
print(f"File: {path.name}, encoding: {encoding}, header in line {header_index + 1}")

raw = pd.read_csv(io.StringIO(text), sep=";", skiprows=header_index, dtype=str)

# Check that every expected column exists, so a format change fails loudly instead of silently
expected = list(STATION_COLUMNS) + [f"{name}{i}" for name in POINT_COLUMNS for i in range(1, MAX_POINTS + 1)]
missing = [column for column in expected if column not in raw.columns]
if missing:
    sys.exit(f"Columns missing, the file format has changed: {missing}")

# ---- stations -----------------------------------------------------------------------------
stations = raw[list(STATION_COLUMNS)].rename(columns=STATION_COLUMNS)
stations["station_id"] = stations["station_id"].astype(int)
stations["n_points"] = pd.to_numeric(stations["n_points"], errors="coerce")
stations["power_kw"] = german_number(stations["power_kw"])
stations["lat"] = german_number(stations["lat"])
stations["lon"] = german_number(stations["lon"])
stations["commissioned"] = pd.to_datetime(stations["commissioned"], format="%d.%m.%Y", errors="coerce").dt.date
stations["station_type"] = stations["station_type"].map(
    {"Normalladeeinrichtung": "normal", "Schnellladeeinrichtung": "fast"}
)
for column in ["operator", "street", "city", "district", "state"]:
    stations[column] = stations[column].str.strip()

# ---- charging points: from wide (6 column groups per row) to long (one row per point) -----
points = []
for i in range(1, MAX_POINTS + 1):
    part = raw[["Ladeeinrichtungs-ID"] + [f"{name}{i}" for name in POINT_COLUMNS]].copy()
    part.columns = ["station_id"] + list(POINT_COLUMNS.values())
    part["point_no"] = i
    points.append(part)
charge_points = pd.concat(points, ignore_index=True)
# A point exists if at least plug type or power is given
charge_points = charge_points.dropna(subset=["plug_types", "power_kw"], how="all")
charge_points["station_id"] = charge_points["station_id"].astype(int)
charge_points["power_kw"] = german_number(charge_points["power_kw"])
charge_points["plug_types"] = charge_points["plug_types"].str.strip()
charge_points = charge_points[["station_id", "point_no", "plug_types", "power_kw", "evse_id"]]

# ---- save -----------------------------------------------------------------------------------
connection = sqlite3.connect(DB_PATH)
stations.to_sql("stations", connection, if_exists="replace", index=False)
charge_points.to_sql("charge_points", connection, if_exists="replace", index=False)
connection.execute("CREATE INDEX IF NOT EXISTS idx_points_station ON charge_points(station_id)")
pd.DataFrame([{"file": path.name, "encoding": encoding, "header_line": header_index + 1,
               "stations": len(stations), "charge_points": len(charge_points)}]) \
    .to_sql("load_info", connection, if_exists="replace", index=False)
connection.close()

print(f"Stations: {len(stations):,}, charging points: {len(charge_points):,}")
print(f"Saved to {DB_PATH} (tables stations, charge_points, load_info)")
