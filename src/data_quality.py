"""Data quality report for the charging station register.

Each check marks stations with a problem. Results:
- docs/data_quality.csv: one row per check with count and share
- table station_flags: one row per station and check that failed (for filtering later)
"""

import sqlite3

import pandas as pd

DB_PATH = "data/charging.db"
# Bounding box of Germany (approximate)
LAT_MIN, LAT_MAX = 47.2, 55.1
LON_MIN, LON_MAX = 5.8, 15.1
FAST_LIMIT_KW = 22  # by German regulation (LSV), fast charging means more than 22 kW
EARLIEST_PLAUSIBLE = "2009-01-01"  # public EV charging hardly existed before
MAX_PLAUSIBLE_POINT_KW = 400  # today's fastest public chargers deliver up to about 400 kW per point

connection = sqlite3.connect(DB_PATH)
stations = pd.read_sql("SELECT * FROM stations", connection)
points = pd.read_sql("SELECT * FROM charge_points", connection)

# Per station: how many points have data, their total and highest power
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
    # Only stations where every point has a power value; otherwise the sum is too small anyway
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
    # "check_name" instead of "check": CHECK is a reserved word in SQL
    rows.append({"check_name": name, "stations": int(mask.sum()), "share_percent": round(100 * mask.mean(), 2)})
    flags.append(pd.DataFrame({"station_id": stations.loc[mask, "station_id"], "check_name": name}))

report = pd.DataFrame(rows).sort_values("stations", ascending=False)
flags = pd.concat(flags, ignore_index=True)
flags.to_sql("station_flags", connection, if_exists="replace", index=False)

# Context numbers for the report (not errors)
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
