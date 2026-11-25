"""Phase 4, step 2: is there enough charging power for the electric cars, today and in 2028?

Benchmark: the EU Alternative Fuels Infrastructure Regulation (AFIR, Regulation (EU) 2023/1804) requires each
member state to provide public charging power of at least 1.3 kW per registered battery electric car and
0.8 kW per plug-in hybrid. AFIR applies to the whole country; here it is used per district as a yardstick,
not as a legal obligation.

Results: table district_demand, docs/district_demand.csv
"""

import sqlite3

import pandas as pd

DB_PATH = "data/charging.db"
KW_PER_BEV, KW_PER_PHEV = 1.3, 0.8  # AFIR fleet-based targets
PROJECTION_YEAR = 2028
MAX_YEARLY_GROWTH = 0.6  # cap the growth rate, so small districts with few cars do not explode
REPORTING_LAG_MONTHS = 6  # the newest months of the register are incomplete (see phase 2)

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

# 10,338 points have no power value: use the median power of points at the same station type instead
median_kw = points.groupby("station_type")["power_kw"].median()
points["power_imputed"] = points["power_kw"].isna()
points["power_kw"] = points["power_kw"].fillna(points["station_type"].map(median_kw))
print("Median power used for missing values:", median_kw.to_dict(), "| imputed points:", points["power_imputed"].sum())

# Installed power today and how fast it grew in the last complete 12 months (before the reporting lag)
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

# ---------------------------------------------------------------- demand today (1 January 2026)
units["required_kw"] = KW_PER_BEV * units["bev"] + KW_PER_PHEV * units["phev"]
units["afir_ratio"] = units["installed_kw"] / units["required_kw"]  # >= 1 means the benchmark is met

# ---------------------------------------------------------------- projection to 1 January 2028
# Growth per year from 2023 to 2026 (3 years), capped; plug-in hybrids are assumed to stay constant
years_ahead = PROJECTION_YEAR - 2026
units["bev_growth_per_year"] = ((units["bev"] / units["bev_2023"]) ** (1 / 3) - 1).clip(upper=MAX_YEARLY_GROWTH)
units["bev_projected"] = units["bev"] * (1 + units["bev_growth_per_year"]) ** years_ahead
units["required_kw_projected"] = KW_PER_BEV * units["bev_projected"] + KW_PER_PHEV * units["phev"]
# Installed power in 2028 if the district keeps building at its recent pace (Nov 2026 -> Jan 2028 ~ 1.1 years)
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

# Germany is far above the EU minimum everywhere, so the minimum cannot tell where to build next.
# Relative target instead: every district should reach at least the median supply level of all districts
# (installed power per AFIR-weighted demand) in 2028.
median_ratio = ranked["afir_ratio_projected"].median()
units["kw_to_median_projected"] = (median_ratio * units["required_kw_projected"] - units["installed_kw_projected"]).clip(lower=0)
units.loc[units["fleet_effect"].astype(bool), "kw_to_median_projected"] = None  # not comparable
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
