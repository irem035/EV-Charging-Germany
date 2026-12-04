"""Wie stabil ist die Rangliste, wenn die drei Signale anders gewichtet werden?

Die Rangliste in priorities.py gibt jedem Signal (Kapazitätslücke 2028, Vergleichslücke, Abdeckungslücke)
das gleiche Gewicht. Das ist eine Entscheidung. Dieses Skript wiederholt die Rangliste mit jeder Gewichtung in
Schritten von 0,1, bei der jedes Signal mindestens 0,1 bekommt (36 Gewichtungen), und lässt jedes Signal einmal
weg. Es zählt, wie oft ein Kreis in den Top 10 bleibt.

Ergebnisse: docs/priority_sensitivity.csv, docs/charts/priority_stability.png
"""

import itertools
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd

from utils import priority_score

DB_PATH = "data/charging.db"
CHART_DIR = "docs/charts"
TOP = 10
SHOW = 15
SIGNALS = ["capacity_gap", "peer_gap", "coverage_gap"]

with sqlite3.connect(DB_PATH) as connection:
    data = pd.read_sql("SELECT * FROM priorities", connection).set_index("car_unit")  # Namen sind nicht eindeutig
    raw = pd.read_sql("SELECT car_unit, kw_to_median_per_1000_evs FROM district_demand", connection)

# Dieselben drei Signale wie in priorities.py (Rohwerte; Perzentile werden für jede Gewichtung neu berechnet)
signals = {
    "capacity_gap": data.index.to_series().map(raw.set_index("car_unit")["kw_to_median_per_1000_evs"]).fillna(0),
    "peer_gap": data["peer_gap"],
    "coverage_gap": data["far_share"],
}
baseline_top = set(data.sort_values("priority_rank").head(TOP).index)

steps = [round(0.1 * i, 1) for i in range(1, 9)]
weightings = [dict(zip(SIGNALS, w)) for w in itertools.product(steps, repeat=3) if round(sum(w), 1) == 1.0]
left_out = [{other: (0.0 if other == name else 0.5) for other in SIGNALS} for name in SIGNALS]


def top_set(weights):
    score, _ = priority_score(signals, weights)
    return set(score.round(10).sort_values(ascending=False).head(TOP).index)


rows = []
in_top = pd.Series(0, index=data.index)
for weights in weightings:
    top = top_set(weights)
    in_top.loc[list(top)] += 1
    rows.append({**weights, "kind": "grid", "overlap_with_equal_weights": len(top & baseline_top)})
for weights in left_out:
    rows.append({**weights, "kind": "one signal left out",
                 "overlap_with_equal_weights": len(top_set(weights) & baseline_top)})
runs = pd.DataFrame(rows)

grid = runs.loc[runs["kind"] == "grid", "overlap_with_equal_weights"]
print(f"{len(weightings)} weightings (each signal 0.1 to 0.8): on average {grid.mean():.1f} of the "
      f"top {TOP} stay the same (minimum {grid.min()})")
print(runs[runs["kind"] != "grid"].to_string(index=False))

result = data[["priority_rank", "unit_name", "state", "type"]].copy()
result["share_of_weightings_in_top_10"] = in_top / len(weightings)
result = result.sort_values("priority_rank")
print(f"\nBaseline top {SHOW} and how often they are in the top {TOP}:")
print(result.head(SHOW).round(2).to_string(index=False))
stable = result.loc[result["share_of_weightings_in_top_10"] >= 0.75, "unit_name"]
print(f"\nIn the top {TOP} in at least 75 % of the weightings: {', '.join(stable)}")
result.round(3).to_csv("docs/priority_sensitivity.csv")

# ---------------------------------------------------------------- Diagramm
top = result.head(SHOW).iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 5.5))
colors = ["#1e8449" if value >= 0.75 else "#f5b041" if value >= 0.4 else "#cacfd2"
          for value in top["share_of_weightings_in_top_10"]]
ax.barh([f"{rank}. {name}" for name, rank in zip(top["unit_name"], top["priority_rank"])],
        100 * top["share_of_weightings_in_top_10"], color=colors)
ax.set_xlabel(f"Share of the {len(weightings)} weightings in which the district is in the top {TOP} (%)")
ax.set_title(f"How stable is the ranking? Top {SHOW} with equal weights")
ax.set_xlim(0, 100)
ax.grid(axis="x", alpha=0.3)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/priority_stability.png", dpi=150)
plt.close()
print("Chart saved")
