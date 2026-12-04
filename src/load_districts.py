"""Phase 3, Schritt 1: Einwohner (Destatis) und Autos (KBA) pro Kreis und die Verbindung zu den Ladesäulen.

Erzeugt in data/charging.db:
- districts:        eine Zeile pro Kreis (5-stelliger Schlüssel): Name, Fläche, Einwohner, Autos, E-Autos
- district_mapping: Kreisname im Ladesäulenregister -> 5-stelliger Schlüssel, mit Art der Zuordnung
"""

import re
import sqlite3
import sys

import pandas as pd

DB_PATH = "data/charging.db"
DESTATIS_FILE = "data/raw/destatis_04_kreise.xlsx"  # Einwohner am 31.12.2024 (Basis Zensus 2022)
KBA_FILES = {year: f"data/raw/kba_fz1_{year}.xlsx" for year in (2023, 2024, 2025, 2026)}  # Bestand am 1. Januar
CITY_TYPES = {"kreisfreie stadt", "stadtkreis"}  # alles andere ist ein Landkreis (Landkreis, Kreis, ...)

# Hanau ist 2026 aus dem Main-Kinzig-Kreis ausgeschieden (neuer Schlüssel 06415). Die Einwohnerzahlen sind von
# 2024, deshalb werden alle Quellen auf die Grenzen von 2024 gebracht: Hanau zählt zum Main-Kinzig-Kreis.
BOUNDARY_CHANGES = {"06415": "06435"}  # neuer Schlüssel -> Schlüssel mit den Grenzen von 2024
MANUAL_MAPPING = {"Kreisfreie Stadt Hanau": "06435"}
# Das KBA zählt Trier (07211) und den Landkreis Trier-Saarburg (07235) als einen Zulassungsbezirk unter 07211.
# Autozahlen gehören deshalb zu einer "car unit" (Zulassungseinheit), die mehrere Kreise umfassen kann.
SHARED_REGISTRATION = {"07235": "07211"}  # Kreis -> Zulassungsbezirk in den KBA-Daten
# Gleicher Kreis, andere Schreibweise in den beiden Quellen
NAME_ALIASES = {"oldenburgoldb": "oldenburgoldenburg"}


def normalise(name):
    """'München, Landeshauptstadt' und 'Kreisfreie Stadt München' -> Schlüssel wie 'munchen' ohne Typwörter."""
    text = name.lower().split(",")[0]  # ', Stadt', ', Landeshauptstadt', ... entfernen
    text = re.sub(r"^(kreisfreie stadt|stadtkreis|landkreis|kreis)\s+", "", text)
    text = text.replace("ß", "ss")
    key = re.sub(r"[^a-zäöü]", "", text)
    return NAME_ALIASES.get(key, key)


def district_type(text):
    return "city" if text.lower() in CITY_TYPES else "county"


# ---------------------------------------------------------------- Destatis: Einwohner
raw = pd.read_excel(DESTATIS_FILE, sheet_name=1, header=None, skiprows=3, dtype=str)
destatis = raw[raw[0].str.fullmatch(r"\d{5}", na=False)].copy()  # nur Zeilen mit 5-stelligem Kreisschlüssel
districts = pd.DataFrame({
    "ars": destatis[0],
    "name": destatis[2].str.strip(),
    "type": destatis[1].map(district_type),
    "area_km2": pd.to_numeric(destatis[4], errors="coerce"),
    "population": pd.to_numeric(destatis[5], errors="coerce"),
})
districts["state_code"] = districts["ars"].str[:2]
districts["car_unit"] = districts["ars"].replace(SHARED_REGISTRATION)  # Schlüssel des KBA-Zulassungsbezirks
print(f"Destatis: {len(districts)} districts, population {districts['population'].sum():,.0f}")

# ---------------------------------------------------------------- KBA: Autos und E-Autos
COLUMN_TOTAL, COLUMN_PHEV, COLUMN_BEV = 4, 9, 10  # Spaltenpositionen im Blatt FZ1.2 (unten mit der Kopfzeile geprüft)
for year, path in KBA_FILES.items():
    sheet = pd.read_excel(path, sheet_name="FZ1.2", header=None, dtype=str)
    header = " ".join(sheet.iloc[8].fillna("").astype(str)).lower()
    if "elektro (bev)" not in header or "plug-in" not in header:
        sys.exit(f"{path}: unexpected header in sheet FZ1.2, the file format has changed")
    if sheet.iloc[8, COLUMN_BEV].lower().strip() != "elektro (bev)":
        sys.exit(f"{path}: column {COLUMN_BEV} is not 'Elektro (BEV)'")
    rows = sheet[sheet[3].str.match(r"^\d{5} ", na=False)]  # '08111 STUTTGART,STADT'
    kba = pd.DataFrame({
        "ars": rows[3].str[:5],
        f"cars_{year}": pd.to_numeric(rows[COLUMN_TOTAL], errors="coerce"),
        f"phev_{year}": pd.to_numeric(rows[COLUMN_PHEV], errors="coerce"),
        f"bev_{year}": pd.to_numeric(rows[COLUMN_BEV], errors="coerce"),
    })
    kba["ars"] = kba["ars"].replace(BOUNDARY_CHANGES)
    kba = kba.groupby("ars", as_index=False).sum()  # zählt Hanau zum Main-Kinzig-Kreis
    unmatched = sorted(set(kba["ars"]) - set(districts["car_unit"]))
    print(f"KBA {year}: {len(kba)} registration districts, BEV {kba[f'bev_{year}'].sum():,.0f}, "
          f"keys not in Destatis: {unmatched}")
    # Autozahlen werden über die car unit verknüpft: Beide Trierer Kreise bekommen die gemeinsamen Zahlen.
    # Auswertungen mit Autozahlen müssen deshalb nach car_unit gruppieren, nicht nach ars.
    districts = districts.merge(kba.rename(columns={"ars": "car_unit"}), on="car_unit", how="left")

no_cars = districts[districts["cars_2026"].isna()]
if len(no_cars):
    sys.exit(f"Districts without car numbers: {no_cars['name'].tolist()}")

# ---------------------------------------------------------------- Kreisnamen im Register zuordnen
connection = sqlite3.connect(DB_PATH)
names = pd.read_sql("SELECT district, state, COUNT(*) AS stations FROM stations GROUP BY district, state", connection)
names["type"] = names["district"].str.extract(r"^(Kreisfreie Stadt|Stadtkreis)", expand=False) \
    .notna().map({True: "city", False: "county"})
names["key"] = names["district"].map(normalise)
districts["key"] = districts["name"].map(normalise)

mapping = names.merge(districts[["ars", "key", "type"]], on=["key", "type"], how="left")
mapping["method"] = mapping["ars"].notna().map({True: "name and type", False: None})

# Zweiter Versuch für Namen ohne Treffer: gleicher Name, Typ wird ignoriert
missing = mapping["ars"].isna()
by_name = districts.drop_duplicates("key", keep=False).set_index("key")["ars"]  # nur eindeutige Namen
mapping.loc[missing, "ars"] = mapping.loc[missing, "key"].map(by_name)
mapping.loc[missing & mapping["ars"].notna(), "method"] = "name only (type differs)"

for district, ars in MANUAL_MAPPING.items():
    rows = mapping["district"] == district
    mapping.loc[rows, "ars"] = ars
    mapping.loc[rows, "method"] = "manual (boundary change)"

still_missing = mapping[mapping["ars"].isna()]
print(f"\nStation district names: {len(names)}, matched: {mapping['ars'].notna().sum()}")
print(mapping["method"].value_counts(dropna=False).to_string())
if len(still_missing):
    print("Not matched:")
    print(still_missing[["district", "state", "stations"]].to_string(index=False))
print("Matched with a different type:")
print(mapping[mapping["method"] == "name only (type differs)"][["district", "ars", "stations"]].to_string(index=False))
multiple = mapping.dropna(subset=["ars"]).groupby("ars")["district"].apply(list)
print("Keys with more than one station name:", multiple[multiple.str.len() > 1].to_dict())

districts.drop(columns="key").to_sql("districts", connection, if_exists="replace", index=False)
mapping[["district", "state", "ars", "method", "stations"]].to_sql(
    "district_mapping", connection, if_exists="replace", index=False
)
connection.close()
print("\nSaved tables districts and district_mapping")
