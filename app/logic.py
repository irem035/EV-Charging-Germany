"""Suchlogik der App, getrennt von der Seite, damit die Tests sie ohne Streamlit prüfen können."""

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0

# Steckernamen im Register -> kurze Namen in der App
PLUG_NAMES = {
    "AC Typ 2 Steckdose": "Type 2",
    "AC Typ 2 Fahrzeugkupplung": "Type 2 cable",
    "DC Fahrzeugkupplung Typ Combo 2 (CCS)": "CCS",
    "DC CHAdeMO": "CHAdeMO",
    "AC Schuko": "Schuko",
    "AC CEE 3-polig": "CEE 3-pin",
    "AC CEE 5-polig": "CEE 5-pin",
    "DC Tesla Fahrzeugkupplung (Typ 2)": "Tesla",
    "AC Typ 1 Steckdose": "Type 1",
    "DC Megawatt Charging System (MCS)": "MCS",
}


def short_plugs(text):
    """'AC Typ 2 Steckdose, DC Fahrzeugkupplung Typ Combo 2 (CCS)' -> ['CCS', 'Type 2'] (sortiert, ohne Doppelte)."""
    if not isinstance(text, str) or not text.strip():
        return []
    names = set()
    for part in text.replace(";", ",").split(","):
        part = part.strip()
        if part:
            names.add(PLUG_NAMES.get(part, part))
    return sorted(names)


def haversine_km(lat, lon, lats, lons):
    """Luftlinie in km von einem Punkt zu vielen Punkten (Großkreis, alle Angaben in Grad)."""
    lat1, lon1 = np.radians(lat), np.radians(lon)
    lat2, lon2 = np.radians(np.asarray(lats, dtype=float)), np.radians(np.asarray(lons, dtype=float))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def nearest_stations(stations, lat, lon, min_kw=0, plug=None, limit=20, max_km=None):
    """Die Ladesäulen, die (lat, lon) am nächsten liegen, die nächste zuerst.

    stations braucht die Spalten lat, lon, max_kw und plugs (Text mit kurzen Steckernamen, z. B. 'CCS, Type 2').
    min_kw: nur Säulen mit mindestens dieser Leistung. plug: nur Säulen mit diesem Stecker (kurzer Name).
    max_km: nur Säulen bis zu dieser Entfernung. Gibt eine Kopie mit der neuen Spalte km zurück.
    """
    if limit < 1:
        raise ValueError("limit must be at least 1")
    mask = stations["max_kw"].fillna(0) >= min_kw
    if plug:
        mask &= stations["plugs"].fillna("").str.split(", ").apply(lambda names: plug in names)
    result = stations[mask].copy()
    result["km"] = haversine_km(lat, lon, result["lat"], result["lon"])
    if max_km is not None:
        result = result[result["km"] <= max_km]
    return result.nsmallest(limit, "km")


def route_url(lat, lon):
    """Google-Maps-Link mit Route zu einem Punkt. Auf dem Handy öffnet er die Google-Maps-App, falls installiert."""
    return f"https://www.google.com/maps/dir/?api=1&destination={lat:.5f},{lon:.5f}"


def group_sites(stations):
    """Eine Zeile pro Standort: Säulen desselben Betreibers an derselben Adresse werden zusammengefasst.

    Parkhäuser haben oft mehrere gemeldete Säulen nebeneinander; in einer Liste der nächsten Säulen wären das
    Doppelte. Pro Standort: höchste Leistung, alle Ladepunkte zusammen, alle Stecker, Anzahl der Säulen.
    """
    data = stations.copy()
    data[["operator", "address", "city"]] = data[["operator", "address", "city"]].fillna("")
    # Gleicher Betreiber, gleiche Adresse und gleicher Ort = ein Standort; ohne Adresse entscheidet die Lage (etwa 100 m)
    no_address = data["address"].str.strip() == ""
    data["_lat"] = data["lat"].round(3).where(no_address, 0)
    data["_lon"] = data["lon"].round(3).where(no_address, 0)
    # 'Konrad-Adenauer-Straße 10' und 'Konrad -Adenauer-Str. 10' sind dieselbe Adresse
    data["_address"] = (data["address"].str.lower().str.replace("ß", "ss")
                        .str.replace(r"strasse\b", "str", regex=True)
                        .str.replace(r"[^0-9a-zäöü]", "", regex=True))
    keys = ["operator", "_address", "city", "_lat", "_lon"]
    sites = data.groupby(keys, sort=False).agg(
        station_id=("station_id", "first"), address=("address", "first"), lat=("lat", "mean"), lon=("lon", "mean"), max_kw=("max_kw", "max"),
        n_points=("n_points", "sum"), stations=("station_id", "size"),
        plugs=("plugs", lambda texts: ", ".join(sorted({p for text in texts.dropna() for p in text.split(", ") if p}))),
        **{column: (column, "first") for column in data.columns
           if column not in keys + ["station_id", "address", "lat", "lon", "max_kw", "n_points", "plugs"]},
    ).reset_index().drop(columns=["_address", "_lat", "_lon"])
    return sites
