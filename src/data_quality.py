"""Bericht zur Datenqualität des Ladesäulenregisters.

Jede Prüfung markiert Ladeeinrichtungen mit einem Problem. Ergebnisse:
- docs/data_quality.csv: eine Zeile pro Prüfung mit Anzahl und Anteil
- Tabelle station_flags: eine Zeile pro Ladeeinrichtung und nicht bestandener Prüfung (zum späteren Filtern)
"""

import sqlite3

import pandas as pd

DB_PATH = "data/charging.db"
# Rechteck um Deutschland (ungefähr)
LAT_MIN, LAT_MAX = 47.2, 55.1
LON_MIN, LON_MAX = 5.8, 15.1
FAST_LIMIT_KW = 22  # laut Ladesäulenverordnung (LSV) heißt Schnellladen mehr als 22 kW
EARLIEST_PLAUSIBLE = "2009-01-01"  # davor gab es kaum öffentliche Ladesäulen
MAX_PLAUSIBLE_POINT_KW = 400  # die schnellsten öffentlichen Ladesäulen liefern heute bis etwa 400 kW pro Punkt

connection = sqlite3.connect(DB_PATH)
stations = pd.read_sql("SELECT * FROM stations", connection)
points = pd.read_sql("SELECT * FROM charge_points", connection)

# Pro Ladeeinrichtung: wie viele Punkte Daten haben, ihre Summe und höchste Leistung
per_station = points.groupby("station_id").agg(
    points_listed=("point_no", "count"),
    points_power_sum=("power_kw", "sum"),
    points_power_max=("power_kw", "max"),
    points_missing_plug=("plug_types", lambda s: s.isna().sum()),
    points_missing_power=("power_kw", lambda s: s.isna().sum()),
)
stations = stations.merge(per_station, on="station_id", how="left")
stations["points_listed"] = stations["points_listed"].fillna(0)

checks = {
    "Coordinates missing or outside Germany":
        ~(stations["lat"].between(LAT_MIN, LAT_MAX) & stations["lon"].between(LON_MIN, LON_MAX)),
    f"Commissioned before {EARLIEST_PLAUSIBLE[:4]}":
        pd.to_datetime(stations["commissioned"]) < EARLIEST_PLAUSIBLE,
    "Commissioning date missing":
        stations["commissioned"].isna(),
    "Number of points differs from points listed":
        stations["n_points"] != stations["points_listed"],
    # Nur Ladeeinrichtungen, bei denen jeder Punkt eine Leistung hat; sonst ist die Summe sowieso zu klein
    "Station power above sum of its points (+1 kW)":
        (stations["points_missing_power"] == 0) & (stations["power_kw"] > stations["points_power_sum"] + 1),
    "Station power below its strongest point (-1 kW)":
        stations["power_kw"] < stations["points_power_max"] - 1,
    f"'Fast' station without any point above {FAST_LIMIT_KW} kW":
        (stations["station_type"] == "fast") & (stations["points_power_max"] <= FAST_LIMIT_KW),
    f"'Normal' station with a point above {FAST_LIMIT_KW} kW":
        (stations["station_type"] == "normal") & (stations["points_power_max"] > FAST_LIMIT_KW),
    f"Charging point above {MAX_PLAUSIBLE_POINT_KW} kW":
        stations["points_power_max"] > MAX_PLAUSIBLE_POINT_KW,
    "Plug type missing for a point":
        stations["points_missing_plug"].fillna(0) > 0,
    "Power missing for a point":
        stations["points_missing_power"].fillna(0) > 0,
    "Postcode not 5 digits":
        ~stations["postcode"].fillna("").str.fullmatch(r"\d{5}"),
}

rows, flags = [], []
for name, mask in checks.items():
    mask = mask.fillna(False)
    # "check_name" statt "check": CHECK ist in SQL ein reserviertes Wort
    rows.append({"check_name": name, "stations": int(mask.sum()), "share_percent": round(100 * mask.mean(), 2)})
    flags.append(pd.DataFrame({"station_id": stations.loc[mask, "station_id"], "check_name": name}))

report = pd.DataFrame(rows).sort_values("stations", ascending=False)
flags = pd.concat(flags, ignore_index=True)
flags.to_sql("station_flags", connection, if_exists="replace", index=False)

# Zahlen zur Einordnung für den Bericht (keine Fehler)
context = {
    "Stations": len(stations),
    "Charging points": len(points),
    "Districts (distinct names)": stations["district"].nunique(),
    "Sites with several stations (same coordinates and operator)":
        int(stations.duplicated(subset=["lat", "lon", "operator"], keep=False).sum()),
    "Stations with at least one quality flag": flags["station_id"].nunique(),
}
connection.close()

report.to_csv("docs/data_quality.csv", index=False)
print(report.to_string(index=False))
print()
for name, value in context.items():
    print(f"{name}: {value:,}")
