"""Search logic of the app, kept apart from the page so the tests can check it without Streamlit."""

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0

# Plug names in the register -> short names shown in the app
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
    """'AC Typ 2 Steckdose, DC Fahrzeugkupplung Typ Combo 2 (CCS)' -> ['CCS', 'Type 2'] (sorted, no duplicates)."""
    if not isinstance(text, str) or not text.strip():
        return []
    names = set()
    for part in text.replace(";", ",").split(","):
        part = part.strip()
        if part:
            names.add(PLUG_NAMES.get(part, part))
    return sorted(names)


def haversine_km(lat, lon, lats, lons):
    """Great-circle distance in km from one point to many points (all in degrees)."""
    lat1, lon1 = np.radians(lat), np.radians(lon)
    lat2, lon2 = np.radians(np.asarray(lats, dtype=float)), np.radians(np.asarray(lons, dtype=float))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def nearest_stations(stations, lat, lon, min_kw=0, plug=None, limit=20, max_km=None):
    """The stations closest to (lat, lon), nearest first.

    stations needs the columns lat, lon, max_kw and plugs (text with short plug names, e.g. 'CCS, Type 2').
    min_kw: only stations with at least this power. plug: only stations that have this plug (short name).
    max_km: only stations within this distance. Returns a copy with a new column km.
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
    """Google Maps link with directions to a point. On a phone it opens the Google Maps app if it is installed."""
    return f"https://www.google.com/maps/dir/?api=1&destination={lat:.5f},{lon:.5f}"
