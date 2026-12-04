"""Phase 4, Schritt 1: Wie weit ist es von jeder Gemeinde zur nächsten Schnellladesäule?

Nutzt den geografischen Mittelpunkt jeder Gemeinde (Destatis) und eine Nächste-Nachbarn-Suche auf der
Erdoberfläche (Haversine-Distanz). Ergebnisse:
- Tabelle municipality_coverage, docs/coverage_gaps.csv
- docs/charts/coverage_curve.png, docs/charts/coverage_map.png
"""

import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import geo
from utils import german_number, nearest_km

DB_PATH = "data/charging.db"
CHART_DIR = "docs/charts"
MUNICIPALITY_FILE = "data/raw/destatis_gemeinden_31122024.xlsx"
FAST_KW = 22  # Schnellladen laut Verordnung: mehr als 22 kW
HPC_KW = 150  # Hochleistungsladen, typisch für Ladestopps auf längeren Fahrten
GAP_KM = 15  # eine Gemeinde gilt als Lücke, wenn die nächste Hochleistungssäule weiter entfernt ist
MIN_POPULATION_GAP_LIST = 5000  # nur Gemeinden mit mindestens so vielen Einwohnern auflisten



# ---------------------------------------------------------------- Gemeinden
raw = pd.read_excel(MUNICIPALITY_FILE, sheet_name=1, header=None, dtype=str)
rows = raw[raw[0] == "60"]  # Satzart 60 = Gemeinde
municipalities = pd.DataFrame({
    "ags": rows[2] + rows[3] + rows[4] + rows[6],  # Land + Regierungsbezirk + Kreis + Gemeinde
    "ars": rows[2] + rows[3] + rows[4],  # 5-stelliger Kreisschlüssel
    "name": rows[7],
    "population": pd.to_numeric(rows[9], errors="coerce"),
    "lon": german_number(rows[14]),
    "lat": german_number(rows[15]),
    "urbanisation": rows[19],  # dicht / mittel / gering besiedelt
}).dropna(subset=["lat", "lon", "population"])
# Das deutsch-luxemburgische Hoheitsgebiet (Grenzflüsse, 0 Einwohner) hat die Platzhalter-Koordinaten 0/0
outside = ~(municipalities["lat"].between(47.2, 55.1) & municipalities["lon"].between(5.8, 15.1))
print("Left out (coordinates outside Germany):", municipalities.loc[outside, "name"].tolist())
municipalities = municipalities[~outside]
print(f"Municipalities: {len(municipalities):,}, population {municipalities['population'].sum():,.0f}")

# ---------------------------------------------------------------- Ladesäulen
connection = sqlite3.connect(DB_PATH)
stations = pd.read_sql(
    """
    SELECT s.station_id, s.lat, s.lon, MAX(p.power_kw) AS max_kw
    FROM stations s JOIN charge_points p USING (station_id)
    WHERE s.station_id NOT IN (SELECT station_id FROM station_flags WHERE check_name LIKE 'Coordinates%')
    GROUP BY s.station_id
    """,
    connection,
)



fast = stations[stations["max_kw"] > FAST_KW]
hpc = stations[stations["max_kw"] >= HPC_KW]
municipalities["km_to_fast"] = nearest_km(fast, municipalities)
municipalities["km_to_hpc"] = nearest_km(hpc, municipalities)
print(f"Fast chargers (> {FAST_KW} kW): {len(fast):,}, high-power chargers (>= {HPC_KW} kW): {len(hpc):,}")

# ---------------------------------------------------------------- Abdeckung der Bevölkerung
total = municipalities["population"].sum()
for km in (5, 10, 15, 20):
    share_fast = municipalities.loc[municipalities["km_to_fast"] <= km, "population"].sum() / total
    share_hpc = municipalities.loc[municipalities["km_to_hpc"] <= km, "population"].sum() / total
    print(f"Population within {km:>2} km: fast {share_fast:.1%}, high-power {share_hpc:.1%}")

gaps = municipalities[(municipalities["km_to_hpc"] > GAP_KM) & (municipalities["population"] >= MIN_POPULATION_GAP_LIST)]
gaps = gaps.sort_values("population", ascending=False)
print(f"\nMunicipalities with at least {MIN_POPULATION_GAP_LIST:,} inhabitants and no high-power charger "
      f"within {GAP_KM} km: {len(gaps)}, together {gaps['population'].sum():,.0f} inhabitants")
print(gaps.head(15)[["name", "population", "km_to_fast", "km_to_hpc"]].round(1).to_string(index=False))

municipalities.to_sql("municipality_coverage", connection, if_exists="replace", index=False)
connection.close()
gaps.round(2).to_csv("docs/coverage_gaps.csv", index=False)

# ---------------------------------------------------------------- Diagramme
km_axis = np.arange(0, 41)
fig, ax = plt.subplots(figsize=(8, 4.5))
for column, label, color in (("km_to_fast", f"fast charger (> {FAST_KW} kW)", "#e67e22"),
                             ("km_to_hpc", f"high-power charger (>= {HPC_KW} kW)", "#c0392b")):
    share = [100 * municipalities.loc[municipalities[column] <= km, "population"].sum() / total for km in km_axis]
    ax.plot(km_axis, share, label=label, color=color, linewidth=2)
ax.set_xlabel("Distance from the municipality centre (km, straight line)")
ax.set_ylabel("Share of population (%)")
ax.set_title("How many people live within a given distance of the next charger?")
ax.grid(alpha=0.3)
ax.legend()
ax.set_ylim(0, 101)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/coverage_curve.png", dpi=150)
plt.close()

fig, ax = geo.base_map()
ordered = municipalities.sort_values("km_to_hpc")  # weit entfernte zuletzt zeichnen, also obenauf
points = ax.scatter(ordered["lon"], ordered["lat"], s=np.clip(ordered["population"] / 2000, 1, 60),
                    c=ordered["km_to_hpc"].clip(upper=30), cmap="YlOrRd", vmin=0, vmax=30, linewidths=0, zorder=2)
ax.scatter(hpc["lon"], hpc["lat"], s=0.15, color="#1f4e79", alpha=0.25, zorder=2,
           label=f"high-power chargers (>= {HPC_KW} kW)")
fig.colorbar(points, ax=ax, shrink=0.6, label="km to the next high-power charger (capped at 30)")
# Die drei Orte liegen an der Ostgrenze, deshalb stehen ihre Namen links (innerhalb der Karte)
named = gaps.head(3)
texts = [f"{name.split(',')[0].split('/')[0]} ({km:.0f} km)" for name, km in zip(named["name"], named["km_to_hpc"])]
for (_, row), text, side in zip(named.iterrows(), texts,
                                geo.label_sides(zip(named["lon"], named["lat"]), texts, prefer="left")):
    geo.label(ax, row["lon"], row["lat"], text, side=side)
ax.legend(loc="lower left", fontsize=8, markerscale=8, bbox_to_anchor=(0, 0.03))
ax.set_title("Distance from every municipality to the next high-power charger\n(dot size = population)")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/coverage_map.png", dpi=150)
plt.close()
print("Charts saved")
