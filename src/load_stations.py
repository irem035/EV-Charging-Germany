"""Liest das Ladesäulenregister der Bundesnetzagentur in die Datenbank ein."""

import io
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from utils import german_number

RAW_DIR = Path("data/raw")
DB_PATH = "data/charging.db"
HEADER_START = "Ladeeinrichtungs-ID"
MAX_POINTS = 6

# Spaltennamen: deutsch -> englisch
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
    """Nimmt die neueste Datei."""
    files = sorted(RAW_DIR.glob("Ladesaeulenregister_BNetzA_*.csv"))
    if not files:
        sys.exit(f"No register file found in {RAW_DIR}")
    return files[-1]


def read_text(path):
    """Liest die Datei als UTF-8 oder Latin-1."""
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"



path = newest_raw_file()
text, encoding = read_text(path)
lines = text.splitlines()

# Zeile mit den Spaltennamen suchen
header_index = next((i for i, line in enumerate(lines) if line.startswith(HEADER_START)), None)
if header_index is None:
    sys.exit(f"Header row starting with '{HEADER_START}' not found: the file format has changed")
print(f"File: {path.name}, encoding: {encoding}, header in line {header_index + 1}")

raw = pd.read_csv(io.StringIO(text), sep=";", skiprows=header_index, dtype=str)

# fehlende Spalten sofort melden
expected = list(STATION_COLUMNS) + [f"{name}{i}" for name in POINT_COLUMNS for i in range(1, MAX_POINTS + 1)]
missing = [column for column in expected if column not in raw.columns]
if missing:
    sys.exit(f"Columns missing, the file format has changed: {missing}")

# Ladesäulen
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

# Ladepunkte: statt 6 Spaltengruppen nebeneinander eine eigene Zeile pro Ladepunkt
points = []
for i in range(1, MAX_POINTS + 1):
    part = raw[["Ladeeinrichtungs-ID"] + [f"{name}{i}" for name in POINT_COLUMNS]].copy()
    part.columns = ["station_id"] + list(POINT_COLUMNS.values())
    part["point_no"] = i
    points.append(part)
charge_points = pd.concat(points, ignore_index=True)
# nur Punkte mit Stecker oder Leistung
charge_points = charge_points.dropna(subset=["plug_types", "power_kw"], how="all")
charge_points["station_id"] = charge_points["station_id"].astype(int)
charge_points["power_kw"] = german_number(charge_points["power_kw"])
charge_points["plug_types"] = charge_points["plug_types"].str.strip()
charge_points = charge_points[["station_id", "point_no", "plug_types", "power_kw", "evse_id"]]

# speichern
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
