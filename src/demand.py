"""Phase 4, Schritt 2: Gibt es genug Ladeleistung für die E-Autos, heute und 2028?

Maßstab: Die EU-Verordnung über die Infrastruktur für alternative Kraftstoffe (AFIR, Verordnung (EU) 2023/1804)
verlangt von jedem Mitgliedstaat öffentliche Ladeleistung von mindestens 1,3 kW pro zugelassenem Batterie-E-Auto
und 0,8 kW pro Plug-in-Hybrid. AFIR gilt für das ganze Land; hier dient sie pro Kreis als Vergleichsmaßstab,
nicht als gesetzliche Pflicht.

Ergebnisse: Tabelle district_demand, docs/district_demand.csv
"""

import sqlite3

import pandas as pd

DB_PATH = "data/charging.db"
KW_PER_BEV, KW_PER_PHEV = 1.3, 0.8  # AFIR-Ziele pro zugelassenem Fahrzeug
PROJECTION_YEAR = 2028
MAX_YEARLY_GROWTH = 0.6  # Wachstumsrate begrenzen, damit kleine Kreise mit wenigen Autos nicht explodieren
REPORTING_LAG_MONTHS = 6  # die neuesten Monate im Register sind unvollständig (siehe Phase 2)

connection = sqlite3.connect(DB_PATH)
units = pd.read_sql("SELECT * FROM unit_indicators", connection)
districts = pd.read_sql("SELECT ars, car_unit, bev_2023, phev_2023 FROM districts", connection)
points = pd.read_sql(
    """
    SELECT d.car_unit, s.station_type, s.commissioned, p.power_kw
    FROM charge_points p
    JOIN stations s USING (station_id)
    JOIN district_mapping m ON s.district = m.district AND s.state = m.state
    JOIN districts d ON d.ars = m.ars
    """,
    connection,
)

# 10.338 Ladepunkte haben keine Leistung: stattdessen der Median der Punkte desselben Säulentyps
median_kw = points.groupby("station_type")["power_kw"].median()
points["power_imputed"] = points["power_kw"].isna()
points["power_kw"] = points["power_kw"].fillna(points["station_type"].map(median_kw))
print("Median power used for missing values:", median_kw.to_dict(), "| imputed points:", points["power_imputed"].sum())

# Installierte Leistung heute und wie schnell sie in den letzten vollständigen 12 Monaten wuchs (vor dem Meldeverzug)
points["commissioned"] = pd.to_datetime(points["commissioned"])
latest = points["commissioned"].max()
window_end = latest - pd.DateOffset(months=REPORTING_LAG_MONTHS)
window_start = window_end - pd.DateOffset(months=12)
recent = points[(points["commissioned"] > window_start) & (points["commissioned"] <= window_end)]
power = pd.DataFrame({
    "installed_kw": points.groupby("car_unit")["power_kw"].sum(),
    "added_kw_per_year": recent.groupby("car_unit")["power_kw"].sum(),
}).fillna(0)
print(f"Build pace measured from {window_start.date()} to {window_end.date()}")

units = units.merge(power, left_on="car_unit", right_index=True, how="left")
first = districts.drop_duplicates("car_unit").set_index("car_unit")[["bev_2023", "phev_2023"]]
units = units.merge(first, left_on="car_unit", right_index=True, how="left")

# ---------------------------------------------------------------- Bedarf heute (1. Januar 2026)
units["required_kw"] = KW_PER_BEV * units["bev"] + KW_PER_PHEV * units["phev"]
units["afir_ratio"] = units["installed_kw"] / units["required_kw"]  # >= 1 heißt: Maßstab erfüllt

# ---------------------------------------------------------------- Prognose für 1. Januar 2028
# Wachstum pro Jahr von 2023 bis 2026 (3 Jahre), begrenzt; Plug-in-Hybride bleiben laut Annahme gleich
years_ahead = PROJECTION_YEAR - 2026
units["bev_growth_per_year"] = ((units["bev"] / units["bev_2023"]) ** (1 / 3) - 1).clip(upper=MAX_YEARLY_GROWTH)
units["bev_projected"] = units["bev"] * (1 + units["bev_growth_per_year"]) ** years_ahead
units["required_kw_projected"] = KW_PER_BEV * units["bev_projected"] + KW_PER_PHEV * units["phev"]
# Installierte Leistung 2028, wenn der Kreis im bisherigen Tempo weiterbaut (Nov. 2026 -> Jan. 2028 ~ 1,1 Jahre)
build_years = (pd.Timestamp(f"{PROJECTION_YEAR}-01-01") - latest).days / 365.25
units["installed_kw_projected"] = units["installed_kw"] + units["added_kw_per_year"] * build_years
units["afir_ratio_projected"] = units["installed_kw_projected"] / units["required_kw_projected"]
units["missing_kw_projected"] = (units["required_kw_projected"] - units["installed_kw_projected"]).clip(lower=0)

germany = units[["installed_kw", "required_kw", "installed_kw_projected", "required_kw_projected"]].sum()
print(f"Germany today: {germany['installed_kw'] / 1000:,.0f} MW installed, "
      f"{germany['required_kw'] / 1000:,.0f} MW AFIR benchmark -> ratio {germany['installed_kw'] / germany['required_kw']:.2f}")
print(f"Germany {PROJECTION_YEAR}: {germany['installed_kw_projected'] / 1000:,.0f} MW installed at current pace, "
      f"{germany['required_kw_projected'] / 1000:,.0f} MW benchmark -> ratio "
      f"{germany['installed_kw_projected'] / germany['required_kw_projected']:.2f}")

ranked = units[~units["fleet_effect"].astype(bool)]
print(f"\nDistricts (without fleet districts) below the AFIR benchmark today: {(ranked['afir_ratio'] < 1).sum()}, "
      f"in {PROJECTION_YEAR} at current pace: {(ranked['afir_ratio_projected'] < 1).sum()}")

# Deutschland liegt überall weit über dem EU-Minimum, deshalb zeigt das Minimum nicht, wo gebaut werden sollte.
# Stattdessen ein relatives Ziel: Jeder Kreis soll 2028 mindestens das mittlere Versorgungsniveau aller Kreise
# erreichen (installierte Leistung pro AFIR-gewichtetem Bedarf).
median_ratio = ranked["afir_ratio_projected"].median()
units["kw_to_median_projected"] = (median_ratio * units["required_kw_projected"] - units["installed_kw_projected"]).clip(lower=0)
units.loc[units["fleet_effect"].astype(bool), "kw_to_median_projected"] = None  # nicht vergleichbar
units["kw_to_median_per_1000_evs"] = 1000 * units["kw_to_median_projected"] / (units["bev_projected"] + units["phev"])
print(f"Median supply level {PROJECTION_YEAR}: {median_ratio:.2f} x the AFIR benchmark "
      f"(= {median_ratio * KW_PER_BEV:.1f} kW per battery electric car)")
behind = units.dropna(subset=["kw_to_median_projected"])
behind = behind[behind["kw_to_median_projected"] > 0]
print(f"Districts below the median in {PROJECTION_YEAR}: {len(behind)}, "
      f"missing power to reach it: {behind['kw_to_median_projected'].sum() / 1000:,.0f} MW")
print(behind.nlargest(12, "kw_to_median_projected")[
    ["unit_name", "state", "bev", "afir_ratio", "afir_ratio_projected", "kw_to_median_projected", "kw_to_median_per_1000_evs"]
].round(2).to_string(index=False))

columns = ["car_unit", "unit_name", "state", "population", "bev", "phev", "installed_kw", "added_kw_per_year",
           "required_kw", "afir_ratio", "bev_growth_per_year", "bev_projected", "required_kw_projected",
           "installed_kw_projected", "afir_ratio_projected", "missing_kw_projected", "kw_to_median_projected",
           "kw_to_median_per_1000_evs", "fleet_effect"]
units[columns].to_sql("district_demand", connection, if_exists="replace", index=False)
connection.close()
units[columns].round(3).to_csv("docs/district_demand.csv", index=False)
