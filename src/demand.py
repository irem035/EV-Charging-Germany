"""Phase 4, Schritt 2: Reicht die Ladeleistung für die E-Autos – heute und im Jahr 2028?

Als Maßstab dient eine EU-Regel (AFIR): Pro E-Auto sollen mindestens 1,3 kW öffentliche Ladeleistung da sein,
pro Plug-in-Hybrid 0,8 kW. Die Regel gilt eigentlich für ganz Deutschland. Hier wird sie für jeden Kreis
einzeln angewendet, nur zum Vergleichen.

Ergebnis: Tabelle district_demand und Datei docs/district_demand.csv
"""

import sqlite3

import pandas as pd

DB_PATH = "data/charging.db"
KW_PER_BEV, KW_PER_PHEV = 1.3, 0.8  # kW pro E-Auto und pro Plug-in-Hybrid laut AFIR
PROJECTION_YEAR = 2028
MAX_YEARLY_GROWTH = 0.6  # höchstens 60 % mehr E-Autos pro Jahr, sonst gibt es bei Kreisen mit wenigen Autos unrealistische Werte
REPORTING_LAG_MONTHS = 6  # neue Säulen werden oft Monate später gemeldet, deshalb fehlen in den letzten 6 Monaten noch welche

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

# Bei 10.338 Ladepunkten fehlt die Leistung. Dort wird der typische Wert (Median) ähnlicher Säulen eingesetzt
median_kw = points.groupby("station_type")["power_kw"].median()
points["power_imputed"] = points["power_kw"].isna()
points["power_kw"] = points["power_kw"].fillna(points["station_type"].map(median_kw))
print("Median power used for missing values:", median_kw.to_dict(), "| imputed points:", points["power_imputed"].sum())

# Wie viel Leistung es heute gibt und wie viel in einem Jahr dazukommt (gemessen in den letzten 12 vollständigen Monaten)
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

# ---------------------------------------------------------------- Bedarf heute (Stand 1. Januar 2026)
units["required_kw"] = KW_PER_BEV * units["bev"] + KW_PER_PHEV * units["phev"]
units["afir_ratio"] = units["installed_kw"] / units["required_kw"]  # 1 oder mehr heißt: genug Leistung

# ---------------------------------------------------------------- Vorhersage für 2028
# Wie stark die E-Autos pro Jahr zunehmen (2023 bis 2026). Annahme: Die Zahl der Plug-in-Hybride bleibt gleich
years_ahead = PROJECTION_YEAR - 2026
units["bev_growth_per_year"] = ((units["bev"] / units["bev_2023"]) ** (1 / 3) - 1).clip(upper=MAX_YEARLY_GROWTH)
units["bev_projected"] = units["bev"] * (1 + units["bev_growth_per_year"]) ** years_ahead
units["required_kw_projected"] = KW_PER_BEV * units["bev_projected"] + KW_PER_PHEV * units["phev"]
# Leistung im Jahr 2028, wenn der Kreis so schnell weiterbaut wie bisher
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

# Jeder Kreis erfüllt die EU-Regel locker. Sie zeigt also nicht, wo Säulen fehlen.
# Deshalb ein eigenes Ziel: Jeder Kreis soll 2028 mindestens so gut versorgt sein wie der mittlere Kreis.
median_ratio = ranked["afir_ratio_projected"].median()
units["kw_to_median_projected"] = (median_ratio * units["required_kw_projected"] - units["installed_kw_projected"]).clip(lower=0)
units.loc[units["fleet_effect"].astype(bool), "kw_to_median_projected"] = None  # Kreise mit vielen Firmenautos lassen sich nicht vergleichen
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
