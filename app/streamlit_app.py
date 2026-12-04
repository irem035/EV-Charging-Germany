"""Interactive map: find the nearest public chargers, and see where new chargers are needed most.

Run:  streamlit run app/streamlit_app.py
Data: app/assets (written by src/export_app_data.py)
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pydeck as pdk
import streamlit as st
from streamlit_geolocation import streamlit_geolocation

from logic import nearest_stations, route_url

ASSETS = Path(__file__).parent / "assets"
HOURS = {"247": "24/7", "Keine Angabe": "not stated", "Eingeschränkt": "limited"}
PLUG_CHOICES = ["any", "CCS", "Type 2", "Type 2 cable", "CHAdeMO", "Schuko", "MCS"]
SOURCES = (
    "Charging stations: Bundesnetzagentur, Ladesäulenregister (CC BY 4.0) · Population and municipalities: "
    "Destatis · Cars: Kraftfahrt-Bundesamt · Boundaries: © GeoBasis-DE / BKG 2026 (dl-de/by-2-0) · "
    "Base map: © CARTO, © OpenStreetMap contributors"
)

st.set_page_config(page_title="EV charging in Germany", page_icon="⚡", layout="wide")


@st.cache_data
def load_stations():
    stations = pd.read_csv(ASSETS / "stations.csv.gz", dtype={"postcode": str})
    prices = ASSETS / "prices.csv"  # optional: station_id, price (ad-hoc prices from AFIR data, see README)
    if prices.exists():
        stations = stations.merge(pd.read_csv(prices), on="station_id", how="left")
    stations["opening_hours"] = stations["opening_hours"].astype(str).map(HOURS).fillna("not stated")
    stations["card"] = stations["payment"].fillna("").str.contains("Kreditkarte|Debitkarte").map({True: "yes", False: ""})
    return stations


@st.cache_data
def load_places():
    return pd.read_csv(ASSETS / "places.csv.gz")


@st.cache_data
def load_districts():
    data = json.loads((ASSETS / "districts.geojson").read_text(encoding="utf-8"))
    colormap = plt.get_cmap("RdYlGn_r")
    for feature in data["features"]:
        score = feature["properties"].get("score")
        if score is None:  # fleet districts are not ranked
            feature["properties"]["color"] = [200, 204, 204, 160]
        else:
            r, g, b, _ = colormap(min(max((score - 0.2) / 0.7, 0), 1))
            feature["properties"]["color"] = [int(255 * r), int(255 * g), int(255 * b), 190]
        feature["properties"].setdefault("rank", "–")
    return data


stations = load_stations()
places = load_places()

st.title("⚡ EV charging in Germany")
find_tab, build_tab = st.tabs(["Find a charger", "Where to build next"])

# ---------------------------------------------------------------- find the nearest chargers
with find_tab:
    left, right = st.columns([1, 3])
    with left:
        start = st.radio("Search from", ["📍 My location", "A place"], horizontal=True)
        if start == "A place":
            place = st.selectbox("Place", places["label"], index=0,
                                 help="Every German municipality; the search starts at its centre.")
            origin = places.loc[places["label"] == place].iloc[0][["lat", "lon"]]
        else:
            st.caption("Tap the button and allow access to your location:")
            position = streamlit_geolocation()
            if position and position.get("latitude") is not None:
                origin = pd.Series({"lat": position["latitude"], "lon": position["longitude"]})
                st.caption(f"Your location (accuracy about {position.get('accuracy') or 0:.0f} m)")
            else:
                origin = None
        min_kw = st.select_slider("Minimum power (kW)", [0, 11, 22, 50, 150, 300], value=0,
                                  help="How fast the car charges. 11-22 kW: a few hours (while shopping or at "
                                       "night). 50 kW and more: fast charging, 20-40 minutes on a trip.")
        plug = st.selectbox("Plug", PLUG_CHOICES,
                            help="Most new electric cars use CCS for fast charging and Type 2 for normal charging.")
        limit = st.slider("Number of chargers", 5, 50, 15, help="How many of the nearest chargers are shown.")
    if origin is None:
        nearest = stations.iloc[0:0].copy()
    else:
        nearest = nearest_stations(stations, origin["lat"], origin["lon"], min_kw=min_kw,
                                   plug=None if plug == "any" else plug, limit=limit)
    nearest["route"] = [route_url(lat, lon) for lat, lon in zip(nearest["lat"], nearest["lon"])]

    with right:
        if origin is None:
            st.info("Waiting for your location. If it does not work, choose \"A place\" instead.")
        elif nearest.empty:
            st.warning("No charger matches these filters.")
        else:
            nearest["color"] = nearest["max_kw"].apply(
                lambda kw: [192, 57, 43] if kw >= 150 else [230, 126, 34] if kw > 22 else [41, 128, 185])
            layers = [
                pdk.Layer("ScatterplotLayer", nearest, id="stations", get_position=["lon", "lat"], get_fill_color="color",
                          get_radius=30, radius_min_pixels=6, radius_max_pixels=12, pickable=True),
                pdk.Layer("ScatterplotLayer", pd.DataFrame([origin]), get_position=["lon", "lat"],
                          get_fill_color=[20, 20, 20], get_radius=20, radius_min_pixels=7, radius_max_pixels=9),
            ]
            view = pdk.ViewState(latitude=origin["lat"], longitude=origin["lon"],
                                 zoom=13 if nearest["km"].max() < 3 else 11 if nearest["km"].max() < 15 else 9)
            tooltip = {"text": "{operator}\n{address}, {city}\n{max_kw} kW · {plugs}"}
            event = st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_style="light",
                                             tooltip=tooltip),
                                    on_select="rerun", selection_mode="single-object", key="charger_map")
            st.caption("Red: 150 kW or more · orange: fast (over 22 kW) · blue: normal charging · black: search point."
                       " Click a charger for the route.")
            chosen = event.selection.get("objects", {}).get("stations", []) if event else []
            if chosen:
                station = chosen[0]
                st.success(f"**{station['operator']}**, {station['address']}, {station['city']} · "
                           f"{station['max_kw']} kW · {station['plugs']}")
                st.link_button("🧭 Route in Google Maps", route_url(station["lat"], station["lon"]), type="primary")

    if not nearest.empty:
        table = nearest.assign(km=nearest["km"].round(1), where=nearest["address"] + ", " + nearest["city"])
        columns = {"route": "Route", "km": "Distance (km)", "operator": "Operator", "where": "Address", "max_kw": "Max. kW",
                   "n_points": "Points", "plugs": "Plugs", "opening_hours": "Opening hours",
                   "card": "Bank card"}
        if "price" in table:
            columns["price"] = "Price"
        st.dataframe(table[list(columns)].rename(columns=columns), hide_index=True, width="stretch",
                     column_config={"Route": st.column_config.LinkColumn(display_text="🧭 open")})
        if "price" not in table:
            st.info("Prices are not in the charging station register. Since 2024, operators must publish ad-hoc "
                    "prices under the EU regulation AFIR (via Mobilithek); adding them is planned.")
        st.caption("Distance as the crow flies from your location or the centre of the municipality. Opening hours and payment "
                   "as reported by the operator.")

# ---------------------------------------------------------------- where to build next
with build_tab:
    st.markdown("Priority score per district from three gaps: charging power missing for 2028, power per "
                "electric car compared with similar districts, and people living more than 10 km from a fast "
                "charger. **Red = build here first.** Grey districts have many fleet registrations and are not "
                "ranked.")
    districts = load_districts()
    ranking = pd.DataFrame([f["properties"] for f in districts["features"] if f["properties"].get("score") is not None])
    ranked = ranking["unit_name"].nunique()
    layer = pdk.Layer("GeoJsonLayer", districts, get_fill_color="properties.color", get_line_color=[255, 255, 255],
                      line_width_min_pixels=0.5, pickable=True)
    tooltip = {"html": "<b>{name}</b><br>Rank {rank} of " + str(ranked) + "<br>Score {score}<br>kW per electric car {kw_per_ev}"
                       "<br>Share of people &gt; 10 km from a fast charger {far_share}"}
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=pdk.ViewState(latitude=51.15, longitude=10.4, zoom=5.6),
                             map_style="light", tooltip=tooltip), height=650)
    top = ranking.drop_duplicates("unit_name").sort_values("rank").head(15)
    st.dataframe(top[["rank", "unit_name", "type", "score", "kw_per_ev", "far_share"]].rename(columns={
        "rank": "Rank", "unit_name": "District", "type": "District type", "score": "Score",
        "kw_per_ev": "kW per electric car", "far_share": "Share > 10 km from fast charger"}),
        hide_index=True, width="stretch")

st.caption(SOURCES)
