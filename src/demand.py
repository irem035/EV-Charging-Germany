"""Phase 4, Schritt 2: Reicht die Ladeleistung heute für die E-Autos?"""

import sqlite3

import pandas as pd

DB_PATH = "data/charging.db"
KW_PER_BEV, KW_PER_PHEV = 1.3, 0.8  # laut AFIR

connection = sqlite3.connect(DB_PATH)
units = pd.read_sql("SELECT * FROM unit_indicators", connection)
points = pd.read_sql(
    """
    SELECT d.car_unit, s.station_type, p.power_kw
    FROM charge_points p
    JOIN stations s USING (station_id)
    JOIN district_mapping m ON s.district = m.district AND s.state = m.state
    JOIN districts d ON d.ars = m.ars
    """,
    connection,
)

# fehlende Leistung mit typischem Wert füllen
median_kw = points.groupby("station_type")["power_kw"].median()
points["power_imputed"] = points["power_kw"].isna()
points["power_kw"] = points["power_kw"].fillna(points["station_type"].map(median_kw))
print("Median power used for missing values:", median_kw.to_dict(), "| imputed points:", points["power_imputed"].sum())

# Leistung heute
units = units.merge(points.groupby("car_unit")["power_kw"].sum().rename("installed_kw"),
                    left_on="car_unit", right_index=True, how="left")
units["installed_kw"] = units["installed_kw"].fillna(0)

# Bedarf heute (Stand 1. Januar 2026)
units["required_kw"] = KW_PER_BEV * units["bev"] + KW_PER_PHEV * units["phev"]
units["afir_ratio"] = units["installed_kw"] / units["required_kw"]  # 1 oder mehr = genug

germany = units[["installed_kw", "required_kw"]].sum()
print(f"Germany: {germany['installed_kw'] / 1000:,.0f} MW installed, "
      f"{germany['required_kw'] / 1000:,.0f} MW AFIR benchmark -> ratio {germany['installed_kw'] / germany['required_kw']:.2f}")

ranked = units[~units["fleet_effect"].astype(bool)]
print(f"\nDistricts (without fleet districts) below the AFIR benchmark: {(ranked['afir_ratio'] < 1).sum()}")

# Ziel: mindestens so gut versorgt wie der mittlere Kreis
median_ratio = ranked["afir_ratio"].median()
units["kw_to_median"] = (median_ratio * units["required_kw"] - units["installed_kw"]).clip(lower=0)
units.loc[units["fleet_effect"].astype(bool), "kw_to_median"] = None  # nicht vergleichbar
units["kw_to_median_per_1000_evs"] = 1000 * units["kw_to_median"] / (units["bev"] + units["phev"])
print(f"Median supply level: {median_ratio:.2f} x the AFIR benchmark "
      f"(= {median_ratio * KW_PER_BEV:.1f} kW per battery electric car)")
behind = units.dropna(subset=["kw_to_median"])
behind = behind[behind["kw_to_median"] > 0]
print(f"Districts below the median: {len(behind)}, "
      f"missing power to reach it: {behind['kw_to_median'].sum() / 1000:,.0f} MW")
print(behind.nlargest(12, "kw_to_median")[
    ["unit_name", "state", "bev", "afir_ratio", "kw_to_median", "kw_to_median_per_1000_evs"]
].round(2).to_string(index=False))

columns = ["car_unit", "unit_name", "state", "population", "bev", "phev", "installed_kw", "required_kw",
           "afir_ratio", "kw_to_median", "kw_to_median_per_1000_evs", "fleet_effect"]
units[columns].to_sql("district_demand", connection, if_exists="replace", index=False)
connection.close()
units[columns].round(3).to_csv("docs/district_demand.csv", index=False)
