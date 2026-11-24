"""Phase 3, step 2: supply indicators per district, per federal state and per year.

Indicators:
- charging points per 1,000 inhabitants (per district)
- electric cars (BEV + plug-in hybrids) per charging point (per car unit, see load_districts.py)
- fast charging points per 100,000 inhabitants
"""

import sqlite3

import matplotlib.pyplot as plt
import pandas as pd

DB_PATH = "data/charging.db"
CHART_DIR = "docs/charts"
FAST_LIMIT_KW = 22

connection = sqlite3.connect(DB_PATH)
districts = pd.read_sql("SELECT * FROM districts", connection)
points = pd.read_sql(
    """
    SELECT m.ars, s.state, s.station_type, s.lat, s.lon, p.power_kw, s.commissioned
    FROM charge_points p
    JOIN stations s USING (station_id)
    JOIN district_mapping m ON s.district = m.district AND s.state = m.state
    """,
    connection,
)

# A point counts as fast if its power is above 22 kW; if its power is missing, the station type decides
points["fast"] = points["power_kw"].gt(FAST_LIMIT_KW) | (points["power_kw"].isna() & (points["station_type"] == "fast"))

per_district = points.groupby("ars").agg(
    points=("fast", "size"), fast_points=("fast", "sum"),
    lat=("lat", "median"), lon=("lon", "median"),  # rough district position for the bubble map
    state=("state", "first"),
)
districts = districts.merge(per_district, on="ars", how="left")
districts[["points", "fast_points"]] = districts[["points", "fast_points"]].fillna(0)
districts["points_per_1000"] = 1000 * districts["points"] / districts["population"]
districts["fast_per_100k"] = 100_000 * districts["fast_points"] / districts["population"]

# Car numbers are shared within a car unit (Trier + Trier-Saarburg), so EV indicators are computed per unit
units = districts.groupby("car_unit").agg(
    unit_name=("name", " + ".join), population=("population", "sum"), points=("points", "sum"),
    fast_points=("fast_points", "sum"), bev=("bev_2026", "first"), phev=("phev_2026", "first"),
    bev_2024=("bev_2024", "first"), cars=("cars_2026", "first"), state=("state", "first"),
    lat=("lat", "median"), lon=("lon", "median"),
)
units["evs"] = units["bev"] + units["phev"]
units["evs_per_point"] = units["evs"] / units["points"]
units["bev_per_1000"] = 1000 * units["bev"] / units["population"]
units["points_per_1000"] = 1000 * units["points"] / units["population"]
units["bev_growth_2024_2026"] = units["bev"] / units["bev_2024"] - 1

# Cars are registered where their owner is based. Carmakers, leasing and fleet companies register many cars
# at their seat (e.g. Wolfsburg), although the cars are driven elsewhere. Such districts are flagged and left
# out of the gap ranking: unusually many cars or electric cars per inhabitant compared with the median.
units["cars_per_1000"] = 1000 * units["cars"] / units["population"]
units["fleet_effect"] = (units["cars_per_1000"] > 1.15 * units["cars_per_1000"].median()) | (
    units["bev_per_1000"] > 2 * units["bev_per_1000"].median()
)
print("Districts flagged for fleet registrations:", units.loc[units["fleet_effect"], "unit_name"].tolist())

# ---------------------------------------------------------------- federal states
states = units.groupby("state").agg(
    population=("population", "sum"), points=("points", "sum"), fast_points=("fast_points", "sum"),
    evs=("evs", "sum"), bev=("bev", "sum"),
)
states["points_per_1000"] = 1000 * states["points"] / states["population"]
states["evs_per_point"] = states["evs"] / states["points"]
states["fast_per_100k"] = 100_000 * states["fast_points"] / states["population"]
germany = states.sum()
print(f"Germany: {1000 * germany['points'] / germany['population']:.2f} points per 1,000 inhabitants, "
      f"{germany['evs'] / germany['points']:.1f} electric cars per point")
print(states[["points_per_1000", "evs_per_point", "fast_per_100k"]].sort_values("evs_per_point").round(2).to_string())

# ---------------------------------------------------------------- years: electric cars vs. new stations
bev_stock = {year: districts.drop_duplicates("car_unit")[f"bev_{year}"].sum() for year in (2023, 2024, 2025, 2026)}
new_bev = {year: bev_stock[year + 1] - bev_stock[year] for year in (2023, 2024, 2025)}
stations_per_year = pd.read_sql(
    "SELECT CAST(SUBSTR(commissioned, 1, 4) AS INTEGER) AS year, COUNT(*) AS n FROM stations GROUP BY year",
    connection,
).set_index("year")["n"]
years = pd.DataFrame({"bev_stock_change": new_bev, "new_stations": stations_per_year.reindex(list(new_bev))})
years["bev_change_vs_previous"] = years["bev_stock_change"].pct_change()
years["stations_change_vs_previous"] = years["new_stations"].pct_change()
print("\nElectric car stock change and new stations per year:")
print(years.round(3).to_string())

# ---------------------------------------------------------------- save
districts.to_sql("district_indicators", connection, if_exists="replace", index=False)
units.reset_index().to_sql("unit_indicators", connection, if_exists="replace", index=False)
connection.close()
units.reset_index().round(3).to_csv("docs/district_indicators.csv", index=False)
states.round(3).to_csv("docs/state_indicators.csv")

# Avoid extreme ratios in districts with very few electric cars, and leave out fleet registration districts
relevant = units[(units["evs"] >= 2000) & ~units["fleet_effect"]]
print("\nMost electric cars per charging point (possible gaps):")
print(relevant.nlargest(10, "evs_per_point")[["unit_name", "state", "evs", "points", "evs_per_point"]].round(1).to_string())
print("\nFewest electric cars per charging point:")
print(relevant.nsmallest(5, "evs_per_point")[["unit_name", "state", "evs", "points", "evs_per_point"]].round(1).to_string())

# ---------------------------------------------------------------- charts
# 1. Federal states: charging points per 1,000 inhabitants and electric cars per point
order = states.sort_values("evs_per_point").index
fig, (left, right) = plt.subplots(1, 2, figsize=(13, 6), sharey=True)
left.barh(order, states.loc[order, "points_per_1000"], color="#7fa7d1")
left.set_xlabel("Charging points per 1,000 inhabitants")
right.barh(order, states.loc[order, "evs_per_point"], color="#c0392b")
right.axvline(germany["evs"] / germany["points"], color="black", linestyle="--", linewidth=1)
right.set_xlabel("Electric cars (BEV + plug-in hybrids) per charging point")
for ax, column, fmt in ((left, "points_per_1000", "{:.1f}"), (right, "evs_per_point", "{:.0f}")):
    for y, value in enumerate(states.loc[order, column]):
        ax.text(value, y, " " + fmt.format(value), va="center", fontsize=8)
    ax.grid(axis="x", alpha=0.3)
fig.suptitle("Charging supply per federal state (stations 11/2026, cars 1/2026, population 12/2024)", fontsize=12)
plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig(f"{CHART_DIR}/states_per_capita.png", dpi=150)
plt.close()

# 2. Bubble map: electric cars per charging point per district
fig, ax = plt.subplots(figsize=(8, 10))
capped = units["evs_per_point"].clip(upper=40)
bubbles = ax.scatter(units["lon"], units["lat"], s=units["evs"] / 150, c=capped, cmap="RdYlGn_r",
                     vmin=5, vmax=40, alpha=0.8, edgecolors="grey", linewidths=0.3)
fleet = units[units["fleet_effect"]]
ax.scatter(fleet["lon"], fleet["lat"], s=fleet["evs"] / 150, facecolors="none", edgecolors="black",
           linewidths=1.2, label="many fleet registrations (left out of ranking)")
ax.legend(loc="lower left", fontsize=8)
fig.colorbar(bubbles, ax=ax, shrink=0.6, label="Electric cars per charging point (capped at 40)")
ax.set_aspect(1.6)
ax.set_xticks([])
ax.set_yticks([])
for side in ax.spines.values():
    side.set_visible(False)
ax.set_title("Electric cars per public charging point by district\n(bubble size = number of electric cars; red = many cars per point)")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/evs_per_point_map.png", dpi=150)
plt.close()

# 3. Years: electric car stock change vs. new stations
fig, ax1 = plt.subplots(figsize=(8, 4.5))
labels = [str(year) for year in years.index]
ax1.bar([i - 0.2 for i in range(len(years))], years["bev_stock_change"] / 1000, width=0.4, color="#2f855a",
        label="Electric car (BEV) stock change, thousands")
ax2 = ax1.twinx()
ax2.bar([i + 0.2 for i in range(len(years))], years["new_stations"] / 1000, width=0.4, color="#7fa7d1",
        label="New charging stations, thousands")
ax1.set_xticks(range(len(years)), labels)
ax1.set_ylabel("BEV stock change (thousands)")
ax2.set_ylabel("New charging stations (thousands)")
ax1.set_title("2024: fewer new electric cars and fewer new charging stations")
handles = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
ax1.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=8)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/evs_vs_stations_by_year.png", dpi=150)
plt.close()
print("\nCharts saved")
