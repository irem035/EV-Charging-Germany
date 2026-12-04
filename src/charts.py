"""Phase 2: die Daten mit vier Diagrammen verstehen (Wachstum, Leistung, Karte, Bundesländer)."""

import os
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd

import geo

DB_PATH = "data/charging.db"
CHART_DIR = "docs/charts"
NORMAL_COLOR, FAST_COLOR = "#7fa7d1", "#c0392b"

os.makedirs(CHART_DIR, exist_ok=True)
connection = sqlite3.connect(DB_PATH)
stations = pd.read_sql("SELECT * FROM stations", connection)
points = pd.read_sql(
    "SELECT p.station_id, p.power_kw, s.commissioned FROM charge_points p JOIN stations s USING (station_id)",
    connection,
)
bad_coordinates = pd.read_sql(
    "SELECT station_id FROM station_flags WHERE check_name LIKE 'Coordinates%'", connection
)["station_id"]
connection.close()

stations["commissioned"] = pd.to_datetime(stations["commissioned"])
points["commissioned"] = pd.to_datetime(points["commissioned"])
latest = stations["commissioned"].max()

# ---------------------------------------------------------------- 1. Wachstum
monthly = (
    stations[stations["commissioned"] >= "2015-01-01"]
    .groupby([stations["commissioned"].dt.to_period("M"), "station_type"])
    .size()
    .unstack(fill_value=0)
)
total = stations.groupby("station_type").size()
before = stations[stations["commissioned"] < "2015-01-01"].groupby("station_type").size()
cumulative = monthly.cumsum() + before.reindex(monthly.columns, fill_value=0)

fig, (top, bottom) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
x = monthly.index.to_timestamp()
top.bar(x, monthly["normal"], width=25, color=NORMAL_COLOR, label="Normal charging (up to 22 kW)")
top.bar(x, monthly["fast"], width=25, bottom=monthly["normal"], color=FAST_COLOR, label="Fast charging (above 22 kW)")
top.set_ylabel("New stations per month")
top.set_title("Public charging stations in Germany: new per month and in total (BNetzA register)")
top.legend(loc="upper left")
top.grid(axis="y", alpha=0.3)
# Betreiber melden neue Säulen oft Monate später, deshalb sind die letzten Monate wohl unvollständig
recent = latest - pd.DateOffset(months=6)
top.axvspan(recent, latest + pd.DateOffset(days=15), color="grey", alpha=0.15)
top.annotate("last 6 months: probably incomplete\n(stations are registered with a delay)",
             xy=(recent, top.get_ylim()[1] * 0.92), ha="right", fontsize=8, color="grey")

bottom.stackplot(x, cumulative["normal"], cumulative["fast"], colors=[NORMAL_COLOR, FAST_COLOR],
                 labels=["Normal charging", "Fast charging"])
bottom.set_ylabel("Stations in operation (total)")
bottom.legend(loc="upper left")
bottom.grid(axis="y", alpha=0.3)
bottom.annotate("Only stations still in operation are listed;\nremoved stations are missing (survivorship bias).",
                xy=(0.99, 0.04), xycoords="axes fraction", ha="right", fontsize=8, color="grey")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/growth.png", dpi=150)
plt.close()

yearly = stations.groupby(stations["commissioned"].dt.year).size()
print("New stations per year:", yearly.loc[2019:].to_dict())

# ---------------------------------------------------------------- 2. Leistungsklassen
bins = [0, 11, 22, 99, 149, 299, 10_000]
labels = ["up to 11 kW", "12-22 kW", "23-99 kW", "100-149 kW", "150-299 kW", "300 kW and more"]
known = points.dropna(subset=["power_kw"]).copy()  # 10.338 Ladepunkte ohne Leistungsangabe werden weggelassen
known["power_class"] = pd.cut(known["power_kw"], bins=bins, labels=labels)
known["year"] = known["commissioned"].dt.year
mix = known[known["year"].between(2015, latest.year)].groupby(["year", "power_class"], observed=False).size().unstack()
share = 100 * mix.div(mix.sum(axis=1), axis=0)

colors = ["#d6e4f0", "#7fa7d1", "#f5b041", "#e67e22", "#c0392b", "#7b241c"]
ax = share.plot(kind="bar", stacked=True, figsize=(11, 5.5), color=colors, width=0.8)
ax.set_xlabel("Year of commissioning")
ax.set_ylabel("Share of new charging points (%)")
ax.set_title("Power of new charging points by year: the shift to high-power charging")
ax.legend(title="Power per point", bbox_to_anchor=(1.01, 1), loc="upper left")
ax.set_ylim(0, 100)
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/power_mix.png", dpi=150)
plt.close()
print("Share of new points with 150 kW or more:",
      (share[["150-299 kW", "300 kW and more"]].sum(axis=1)).round(1).loc[2019:].to_dict())

# ---------------------------------------------------------------- 3. Karte
on_map = stations[~stations["station_id"].isin(bad_coordinates)]
fig, (left, right) = plt.subplots(1, 2, figsize=(13, 8.5))
hexes = left.hexbin(on_map["lon"], on_map["lat"], gridsize=70, bins="log", cmap="Blues", mincnt=1, zorder=2)
left.set_title(f"All {len(on_map):,} stations (density)")
fig.colorbar(hexes, ax=left, shrink=0.6, label="Stations per hexagon (log scale)")
fast = on_map[on_map["station_type"] == "fast"]
right.scatter(on_map["lon"], on_map["lat"], s=0.3, color="#cacfd2", zorder=1)
right.scatter(fast["lon"], fast["lat"], s=1.5, color=FAST_COLOR, zorder=2)
right.set_title(f"{len(fast):,} fast charging stations (red)")
for ax in (left, right):
    geo.draw(ax, "country", facecolor="#f8f9f9", edgecolor="#566573", linewidth=0.8, zorder=0)
    geo.draw(ax, "states", edgecolor="#808b96", linewidth=0.5, zorder=3)
    geo.style(ax)
fig.suptitle("Public charging stations in Germany (BNetzA register, 12 Nov 2026)", fontsize=13)
plt.tight_layout(rect=[0, 0, 1, 0.94])  # Platz für die Gesamtüberschrift lassen
plt.savefig(f"{CHART_DIR}/map.png", dpi=150)
plt.close()

# ---------------------------------------------------------------- 4. Bundesländer
by_state = stations.groupby("state").agg(
    stations=("station_id", "count"),
    points=("n_points", "sum"),
    fast_share=("station_type", lambda s: 100 * (s == "fast").mean()),
).sort_values("points")

fig, (left, right) = plt.subplots(1, 2, figsize=(13, 6), sharey=True)
left.barh(by_state.index, by_state["points"], color=NORMAL_COLOR)
left.set_xlabel("Charging points")
left.set_title("Charging points per federal state")
for y, value in enumerate(by_state["points"]):
    left.text(value, y, f" {value:,.0f}", va="center", fontsize=8)
right.barh(by_state.index, by_state["fast_share"], color=FAST_COLOR)
right.set_xlabel("Share of fast charging stations (%)")
right.set_title("Share of fast charging stations")
for y, value in enumerate(by_state["fast_share"]):
    right.text(value, y, f" {value:.0f} %", va="center", fontsize=8)
for ax in (left, right):
    ax.grid(axis="x", alpha=0.3)
fig.suptitle("Federal states compared (absolute numbers; per inhabitant follows in phase 3)", fontsize=12)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/states.png", dpi=150)
plt.close()
print(by_state.sort_values("points", ascending=False).round(1).to_string())
print("Charts saved to", CHART_DIR)
