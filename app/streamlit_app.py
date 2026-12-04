"""Interactive map: find the nearest public chargers, and see where new chargers are needed most.

Run:  streamlit run app/streamlit_app.py
Data: app/assets (written by src/export_app_data.py)
"""

import json
from html import escape
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pydeck as pdk
import streamlit as st
from streamlit_geolocation import streamlit_geolocation

from logic import nearest_stations, route_url

ASSETS = Path(__file__).parent / "assets"
HOURS = {"247": "24/7", "Keine Angabe": "", "Eingeschränkt": "limited hours"}
POWER_CHOICES = {"Any power": 0, "11+ kW": 11, "22+ kW": 22, "50+ kW": 50, "150+ kW": 150}
PLUG_CHOICES = ["Any plug", "CCS", "Type 2", "Type 2 cable", "CHAdeMO", "Schuko", "MCS"]
SPEEDS = [  # (from kW, label, colour) – the same colours on the map and in the list
    (150, "Ultra fast", "#0f766e"),
    (23, "Fast", "#14b8a6"),
    (0, "Normal", "#94a3b8"),
]
SOURCES = ("Data: Bundesnetzagentur (CC BY 4.0), Destatis, KBA · Boundaries: © GeoBasis-DE / BKG 2026 "
           "(dl-de/by-2-0)")
STYLE = """
<style>
.block-container {padding-top: 2rem; max-width: 760px;}
h1.title {font-size: 1.7rem; margin: 0 0 .2rem 0;}
p.subtitle {color: #6b7280; margin: 0 0 1rem 0;}
.card {background: #fff; border: 1px solid #e5e7eb; border-radius: 14px; padding: 12px 14px; margin-bottom: 10px;
       display: flex; align-items: center; gap: 14px; box-shadow: 0 1px 3px rgba(0, 0, 0, .05);}
.card.chosen {border: 2px solid #0f766e;}
.card .km {min-width: 58px; text-align: center; font-size: 1.2rem; font-weight: 700; color: #111827;}
.card .km small {display: block; font-size: .7rem; font-weight: 400; color: #6b7280;}
.card .info {flex: 1; min-width: 0;}
.card .operator {font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.card .address {color: #6b7280; font-size: .85rem;}
.card .chips span {display: inline-block; font-size: .72rem; padding: 2px 8px; border-radius: 999px;
                   background: #f1f5f9; color: #334155; margin: 5px 4px 0 0;}
.card .chips span.power {color: #fff; font-weight: 600;}
.card a.route {background: #0f766e; color: #fff !important; padding: 9px 12px; border-radius: 10px;
               text-decoration: none; font-weight: 600; font-size: .85rem; white-space: nowrap;}
.legend span {display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin: 0 4px 0 10px;}
</style>
"""

st.set_page_config(page_title="EV charging in Germany", layout="centered")
st.markdown(STYLE, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_stations(version):
    stations = pd.read_csv(ASSETS / "stations.csv.gz", dtype={"postcode": str})
    prices = ASSETS / "prices.csv"  # optional: station_id, price (ad-hoc prices from AFIR data, see README)
    if prices.exists():
        stations = stations.merge(pd.read_csv(prices), on="station_id", how="left")
    stations["opening_hours"] = stations["opening_hours"].astype(str).map(HOURS).fillna("")
    stations["card"] = stations["payment"].fillna("").str.contains("Kreditkarte|Debitkarte")
    return stations


@st.cache_data(show_spinner=False)
def load_places(version):
    return pd.read_csv(ASSETS / "places.csv.gz")


@st.cache_data(show_spinner=False)
def load_districts(version):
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


def version(name):
    """Time the data file was written: the cache is renewed when the file changes."""
    return (ASSETS / name).stat().st_mtime


def speed(kw):
    """(label, colour) for a charging power."""
    for limit, label, color in SPEEDS:
        if kw >= limit:
            return label, color
    return SPEEDS[-1][1:]


def rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def card(row, chosen=False):
    """One charger as a card: distance, operator, address, power, plugs and a route button."""
    label, color = speed(row["max_kw"])
    chips = [f'<span class="power" style="background:{color}">{row["max_kw"]:g} kW · {label}</span>']
    chips += [f"<span>{escape(plug)}</span>" for plug in str(row["plugs"]).split(", ") if plug and plug != "nan"]
    if row["n_points"] > 1:
        chips.append(f"<span>{row['n_points']:.0f} points</span>")
    if row["opening_hours"]:
        chips.append(f"<span>{row['opening_hours']}</span>")
    if row["card"]:
        chips.append("<span>bank card</span>")
    if "price" in row and pd.notna(row["price"]):
        chips.append(f"<span>{escape(str(row['price']))}</span>")
    return f"""
<div class="card{' chosen' if chosen else ''}">
  <div class="km">{row['km']:.1f}<small>km</small></div>
  <div class="info">
    <div class="operator">{escape(str(row['operator']))}</div>
    <div class="address">{escape(str(row['address']))}, {escape(str(row['city']))}</div>
    <div class="chips">{''.join(chips)}</div>
  </div>
  <a class="route" href="{route_url(row['lat'], row['lon'])}" target="_blank">Route</a>
</div>"""


stations = load_stations(version("stations.csv.gz"))
places = load_places(version("places.csv.gz"))

st.markdown('<h1 class="title">Charge nearby</h1>', unsafe_allow_html=True)
find_tab, build_tab = st.tabs(["Find a charger", "Where to build next"])

# ---------------------------------------------------------------- find the nearest chargers
with find_tab:
    start = st.segmented_control("Search from", ["My location", "Place"], default="My location",
                                 label_visibility="collapsed")
    origin = None
    if start == "Place":
        place = st.selectbox("Place", places["label"], index=None, placeholder="Town or city, e.g. Stuttgart",
                             label_visibility="collapsed")
        if place:
            origin = places.loc[places["label"] == place].iloc[0][["lat", "lon"]]
    else:
        button, text = st.columns([1, 9], vertical_alignment="center")
        with button:
            position = streamlit_geolocation()
        if position and position.get("latitude") is not None:
            origin = pd.Series({"lat": position["latitude"], "lon": position["longitude"]})
            text.caption(f"Your location (± {position.get('accuracy') or 0:.0f} m)")
        else:
            text.caption("Use my location")

    with st.expander("Filters"):
        min_kw = POWER_CHOICES[st.segmented_control("Power", list(POWER_CHOICES), default="Any power",
                                                    help="11-22 kW: a few hours (shopping, overnight). "
                                                         "50 kW and more: fast charging on a trip.")
                               or "Any power"]
        plug = st.selectbox("Plug", PLUG_CHOICES, help="Most new electric cars: CCS for fast, Type 2 for normal.")
        limit = st.segmented_control("Show", [10, 20, 50], default=10, format_func=lambda n: f"{n} nearest") or 10

    if origin is None:
        st.info("Tap the location button to search around you, or choose a place.")
    else:
        nearest = nearest_stations(stations, origin["lat"], origin["lon"], min_kw=min_kw,
                                   plug=None if plug == "Any plug" else plug, limit=limit)
        if nearest.empty:
            st.warning("No charger matches these filters.")
        else:
            nearest["color"] = nearest["max_kw"].map(lambda kw: rgb(speed(kw)[1]))
            layers = [
                pdk.Layer("ScatterplotLayer", nearest, id="stations", get_position=["lon", "lat"],
                          get_fill_color="color", get_line_color=[255, 255, 255], stroked=True,
                          line_width_min_pixels=2, get_radius=30, radius_min_pixels=7, radius_max_pixels=13,
                          pickable=True),
                pdk.Layer("ScatterplotLayer", pd.DataFrame([origin]), get_position=["lon", "lat"],
                          get_fill_color=[37, 99, 235], get_line_color=[255, 255, 255], stroked=True,
                          line_width_min_pixels=3, get_radius=20, radius_min_pixels=8, radius_max_pixels=10),
            ]
            farthest = nearest["km"].max()
            view = pdk.ViewState(latitude=origin["lat"], longitude=origin["lon"],
                                 zoom=14 if farthest < 1.5 else 13 if farthest < 3 else 11 if farthest < 15 else 9)
            tooltip = {"text": "{operator}\n{max_kw} kW · {plugs}"}
            event = st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_style="light",
                                             tooltip=tooltip),
                                    height=330, on_select="rerun", selection_mode="single-object",
                                    key="charger_map")
            legend = "".join(f'<span style="background:{color}"></span>{label}' for _, label, color in SPEEDS)
            st.markdown(f'<div class="legend" style="font-size:.8rem;color:#6b7280">{legend}'
                        f'<span style="background:#2563eb"></span>You</div>', unsafe_allow_html=True)

            chosen = event.selection.get("objects", {}).get("stations", []) if event else []
            chosen_id = chosen[0]["station_id"] if chosen else None
            if chosen_id is not None:  # the charger tapped on the map comes first
                nearest = pd.concat([nearest[nearest["station_id"] == chosen_id],
                                     nearest[nearest["station_id"] != chosen_id]])
            st.markdown("".join(card(row, row["station_id"] == chosen_id) for _, row in nearest.iterrows()),
                        unsafe_allow_html=True)
            if "price" not in nearest:
                st.caption("Prices are not in the register yet. Operators must publish them under the EU "
                           "regulation AFIR; adding them is planned.")
            st.caption("Distance as the crow flies. Opening hours and payment as reported by the operator.")

# ---------------------------------------------------------------- where to build next
with build_tab:
    st.markdown("Where are new chargers needed most? Each district gets a priority score from three gaps: "
                "charging power missing for 2028, power per electric car compared with similar districts, and "
                "people living more than 10 km from a fast charger. **Red = build here first**; grey districts "
                "have many fleet registrations and are not ranked.")
    districts = load_districts(version("districts.geojson"))
    ranking = pd.DataFrame([f["properties"] for f in districts["features"] if f["properties"].get("score") is not None])
    ranked = ranking["unit_name"].nunique()
    layer = pdk.Layer("GeoJsonLayer", districts, get_fill_color="properties.color", get_line_color=[255, 255, 255],
                      line_width_min_pixels=0.5, pickable=True)
    tooltip = {"html": "<b>{name}</b><br>Rank {rank} of " + str(ranked) + "<br>Score {score}"
                       "<br>kW per electric car {kw_per_ev}<br>Share of people &gt; 10 km from a fast charger "
                       "{far_share}"}
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=pdk.ViewState(latitude=51.15, longitude=10.4,
                                                                              zoom=4.9),
                             map_style="light", tooltip=tooltip), height=520)
    top = ranking.drop_duplicates("unit_name").sort_values("rank").head(15)
    st.dataframe(top[["rank", "unit_name", "type", "score", "kw_per_ev", "far_share"]].rename(columns={
        "rank": "Rank", "unit_name": "District", "type": "District type", "score": "Score",
        "kw_per_ev": "kW per electric car", "far_share": "Share > 10 km from fast charger"}),
        hide_index=True, width="stretch")

st.markdown(f'<p style="font-size:.7rem;color:#9ca3af;margin-top:2rem">{SOURCES}</p>', unsafe_allow_html=True)
