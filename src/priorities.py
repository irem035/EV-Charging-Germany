"""Phase 4, steps 3 and 4: district types (clustering) and a ranking of where to build next.

1. District types: k-means on four features (population density, share of people in densely populated
   municipalities, cars per inhabitant, electric cars per inhabitant). The number of types is chosen with the
   silhouette score. Districts are then compared with similar districts, not with all of Germany.
2. Priority score per district (car unit), from three signals, each turned into a percentile (0 = best, 1 = worst):
   - capacity gap 2028: power missing to reach the median supply level (per 1,000 electric cars)
   - peer gap: charging power per electric car compared with the median of the same district type
   - coverage gap: share of the population more than 10 km from the next high-power charger
   The score is the mean of the three percentiles. Fleet registration districts are left out.

Results: tables district_types, priorities; docs/priorities.csv; charts district_types.png, priority_map.png
"""

import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

DB_PATH = "data/charging.db"
CHART_DIR = "docs/charts"
RANDOM_STATE = 42
COVERAGE_KM = 10
TOP_N = 15

connection = sqlite3.connect(DB_PATH)
demand = pd.read_sql("SELECT * FROM district_demand", connection)
units = pd.read_sql("SELECT car_unit, cars_per_1000, bev_per_1000, evs, points, lat, lon FROM unit_indicators", connection)
districts = pd.read_sql("SELECT ars, car_unit, area_km2 FROM districts", connection)
municipalities = pd.read_sql("SELECT ars, population, urbanisation, km_to_hpc FROM municipality_coverage", connection)

# ---------------------------------------------------------------- features per car unit
municipalities = municipalities.merge(districts[["ars", "car_unit"]], on="ars", how="left")
municipalities["dense"] = municipalities["urbanisation"].str.startswith("dicht", na=False)
municipalities["far"] = municipalities["km_to_hpc"] > COVERAGE_KM
per_unit = municipalities.groupby("car_unit").apply(
    lambda g: pd.Series({
        "dense_share": (g["population"] * g["dense"]).sum() / g["population"].sum(),
        "far_share": (g["population"] * g["far"]).sum() / g["population"].sum(),
    }),
    include_groups=False,
)
area = districts.groupby("car_unit")["area_km2"].sum()

data = demand.merge(units, on="car_unit").merge(per_unit, left_on="car_unit", right_index=True)
data["density"] = data["population"] / data["car_unit"].map(area)
data["kw_per_ev"] = data["installed_kw"] / (data["bev"] + data["phev"])
data = data[~data["fleet_effect"].astype(bool)].copy()
print(f"Districts (car units) in the ranking: {len(data)} (fleet districts left out)")

# ---------------------------------------------------------------- 1. district types
features = pd.DataFrame({
    "log_density": np.log10(data["density"]),
    "dense_share": data["dense_share"],
    "cars_per_1000": data["cars_per_1000"],
    "bev_per_1000": data["bev_per_1000"],
})
X = StandardScaler().fit_transform(features)  # same scale for all features, otherwise density would dominate
best_k, best_score = None, -1
for k in range(3, 7):
    labels = KMeans(n_clusters=k, n_init=20, random_state=RANDOM_STATE).fit_predict(X)
    score = silhouette_score(X, labels)
    print(f"k={k}: silhouette {score:.3f}")
    if score > best_score:
        best_k, best_score = k, score
data["type_id"] = KMeans(n_clusters=best_k, n_init=20, random_state=RANDOM_STATE).fit_predict(X)

# Name the types by their typical density (from most to least dense)
profile = data.groupby("type_id").agg(
    districts=("car_unit", "count"), density=("density", "median"), dense_share=("dense_share", "median"),
    bev_per_1000=("bev_per_1000", "median"), cars_per_1000=("cars_per_1000", "median"),
    kw_per_ev=("kw_per_ev", "median"),
).sort_values("density", ascending=False)
# Names come from the profile: types whose people mostly live in densely populated municipalities are cities;
# the other types are counties, ordered by electric cars per inhabitant.
profile["type"] = None
cities = profile["dense_share"] >= 0.5
profile.loc[cities, "type"] = ["Cities" if i == 0 else f"Cities {i + 1}" for i in range(cities.sum())]
county_names = ["Counties, many electric cars", "Counties, few electric cars", "Counties, medium"]
counties = profile[~cities].sort_values("bev_per_1000", ascending=False).index
profile.loc[counties, "type"] = county_names[:len(counties)] + [f"Counties {i}" for i in range(len(counties) - 3)]
data["type"] = data["type_id"].map(profile["type"])
print(f"\nChosen: {best_k} district types")
print(profile.round(2).to_string())

# ---------------------------------------------------------------- 2. priority score
type_median = data.groupby("type")["kw_per_ev"].transform("median")
data["peer_gap"] = 1 - data["kw_per_ev"] / type_median  # > 0: less power per electric car than similar districts
signals = {
    "capacity_gap": data["kw_to_median_per_1000_evs"].fillna(0),
    "peer_gap": data["peer_gap"],
    "coverage_gap": data["far_share"],
}
for name, values in signals.items():
    data[f"{name}_pct"] = values.rank(pct=True)  # 1 = largest gap
data["priority_score"] = data[[f"{name}_pct" for name in signals]].mean(axis=1)
data = data.sort_values("priority_score", ascending=False)
data["priority_rank"] = range(1, len(data) + 1)

show = ["priority_rank", "unit_name", "state", "type", "priority_score", "kw_per_ev", "afir_ratio_projected",
        "kw_to_median_projected", "far_share"]
print(f"\nTop {TOP_N} districts where to build next:")
print(data.head(TOP_N)[show].round(2).to_string(index=False))

data[["car_unit", "unit_name", "state", "type", "density", "dense_share", "cars_per_1000", "bev_per_1000"]] \
    .to_sql("district_types", connection, if_exists="replace", index=False)
data[show + ["car_unit", "capacity_gap_pct", "peer_gap_pct", "coverage_gap_pct", "peer_gap", "lat", "lon"]] \
    .to_sql("priorities", connection, if_exists="replace", index=False)
connection.close()
data[show + ["capacity_gap_pct", "peer_gap_pct", "coverage_gap_pct"]].round(3).to_csv("docs/priorities.csv", index=False)

# ---------------------------------------------------------------- charts
colors = dict(zip(profile["type"], ["#1f4e79", "#2e86c1", "#76b041", "#f5b041", "#c0392b", "#7b241c"]))
fig, ax = plt.subplots(figsize=(9, 6))
for type_name, group in data.groupby("type"):
    ax.scatter(group["density"], group["kw_per_ev"], s=group["evs"] / 200, alpha=0.7, color=colors[type_name],
               label=f"{type_name} ({len(group)})")
ax.set_xscale("log")
ax.set_xlabel("Inhabitants per km² (log scale)")
ax.set_ylabel("Public charging power per electric car (kW)")
ax.set_title(f"District types found by k-means (k = {best_k}) and charging power per electric car")
ax.legend(fontsize=8, markerscale=0.5)
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/district_types.png", dpi=150)
plt.close()

fig, ax = plt.subplots(figsize=(8, 10))
dots = ax.scatter(data["lon"], data["lat"], s=np.clip(data["evs"] / 150, 8, 400), c=data["priority_score"],
                  cmap="RdYlGn_r", vmin=0.2, vmax=0.9, alpha=0.85, edgecolors="grey", linewidths=0.3)
for _, row in data.head(TOP_N).iterrows():
    ax.annotate(f"{row['priority_rank']}", (row["lon"], row["lat"]), fontsize=8, fontweight="bold",
                ha="center", va="center")
fig.colorbar(dots, ax=ax, shrink=0.6, label="Priority score (higher = build here first)")
ax.set_aspect(1.6)
ax.set_xticks([])
ax.set_yticks([])
for side in ax.spines.values():
    side.set_visible(False)
ax.set_title(f"Where to build next: priority score per district\n(numbers = top {TOP_N}; bubble size = electric cars)")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/priority_map.png", dpi=150)
plt.close()
print("Charts saved")
