"""Die kleinen Datendateien für die Web-App schreiben (app/assets), damit die App ohne Datenbank läuft.

- stations.csv.gz:       eine Zeile pro Standort (Säulen eines Betreibers an einer Adresse) mit Adresse, Betreiber,
                         Leistung, Steckern (BNetzA, CC BY 4.0)
- places.csv.gz:         jede Gemeinde mit ihrem Mittelpunkt, für die Ortssuche (Destatis)
- districts.geojson:     Kreisgrenzen (BKG VG2500, dl-de/by-2-0) mit der Rangliste

Nach priorities.py ausführen.
"""

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import geo  # noqa: E402
from logic import group_sites, short_plugs  # noqa: E402

DB_PATH = "data/charging.db"
OUT_DIR = Path("app/assets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

connection = sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------- Ladesäulen
stations = pd.read_sql(
    """
    SELECT s.station_id, s.operator, s.station_type, s.n_points, s.power_kw AS station_kw, s.commissioned,
           s.street, s.house_number, s.postcode, s.city, s.lat, s.lon, s.payment, s.opening_hours,
           MAX(p.power_kw) AS point_kw, GROUP_CONCAT(p.plug_types, ', ') AS plug_types
    FROM stations s LEFT JOIN charge_points p USING (station_id)
    WHERE s.station_id NOT IN (SELECT station_id FROM station_flags WHERE check_name LIKE 'Coordinates%')
    GROUP BY s.station_id
    """,
    connection,
)
stations["max_kw"] = stations[["point_kw", "station_kw"]].max(axis=1).round(1)
stations["plugs"] = stations["plug_types"].apply(lambda text: ", ".join(short_plugs(text)))
stations["address"] = (stations["street"].fillna("") + " " + stations["house_number"].fillna("")).str.strip()
stations["lat"] = stations["lat"].round(5)
stations["lon"] = stations["lon"].round(5)
columns = ["station_id", "operator", "station_type", "max_kw", "n_points", "plugs", "address", "postcode", "city",
           "lat", "lon", "payment", "opening_hours", "commissioned"]
sites = group_sites(stations[columns])  # Säulen eines Betreibers an einer Adresse werden ein Standort
sites["lat"], sites["lon"] = sites["lat"].round(5), sites["lon"].round(5)
sites.to_csv(OUT_DIR / "stations.csv.gz", index=False, compression="gzip")
print(f"stations.csv.gz: {len(stations):,} stations at {len(sites):,} sites")

# ---------------------------------------------------------------- Orte für die Suche
places = pd.read_sql("SELECT ags, ars, name, population, lat, lon FROM municipality_coverage", connection)
district_names = pd.read_sql("SELECT ars, name AS district FROM districts", connection)
places = places.merge(district_names, on="ars", how="left")
places["name"] = places["name"].str.split(",").str[0].str.strip()
places["label"] = places["name"] + " (" + places["district"].fillna("") + ")"
places = places.sort_values("population", ascending=False)
places[["label", "population", "lat", "lon"]].round(5).to_csv(OUT_DIR / "places.csv.gz", index=False,
                                                              compression="gzip")
print(f"places.csv.gz: {len(places):,} municipalities")

# ---------------------------------------------------------------- Kreise mit Rangliste
ranking = pd.read_sql(
    "SELECT car_unit, priority_rank, unit_name, type, priority_score, kw_per_ev, far_share FROM priorities",
    connection,
).set_index("car_unit")
car_unit = pd.read_sql("SELECT ars, car_unit FROM districts", connection).set_index("ars")["car_unit"]
car_unit["06415"] = car_unit["06435"]  # Hanau: seit 2026 eigener Kreis, in diesem Projekt zum Main-Kinzig-Kreis gezählt
connection.close()

features = []
for area in geo.load("districts"):
    unit = car_unit.get(area["ars"])
    properties = {"name": area["name"], "kind": area["type"]}
    if unit in ranking.index:
        row = ranking.loc[unit]
        properties |= {"rank": int(row["priority_rank"]), "score": round(float(row["priority_score"]), 3),
                       "type": row["type"], "kw_per_ev": round(float(row["kw_per_ev"]), 2),
                       "far_share": round(float(row["far_share"]), 3), "unit_name": row["unit_name"]}
    rings = [[[round(lon, 4), round(lat, 4)] for lon, lat in ring] for ring in area["rings"]]
    features.append({"type": "Feature", "properties": properties,
                     "geometry": {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}})
geojson = {"type": "FeatureCollection", "features": features,
           "attribution": "© GeoBasis-DE / BKG 2026 (dl-de/by-2-0)"}
(OUT_DIR / "districts.geojson").write_text(json.dumps(geojson, ensure_ascii=False, separators=(",", ":")),
                                          encoding="utf-8")
print(f"districts.geojson: {len(features)} districts")
for path in sorted(OUT_DIR.iterdir()):
    print(f"  {path.name}: {path.stat().st_size / 1e6:.1f} MB")
