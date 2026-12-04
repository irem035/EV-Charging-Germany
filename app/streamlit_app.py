"""App: die nächsten Ladesäulen finden. Start: streamlit run app/streamlit_app.py"""

import json
from html import escape
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pydeck as pdk
import streamlit as st
import streamlit.components.v1 as components
from streamlit_geolocation import streamlit_geolocation

from logic import nearest_stations, route_url

ASSETS = Path(__file__).parent / "assets"
HOURS = {"247": "24/7", "Keine Angabe": "", "Eingeschränkt": "eingeschränkt geöffnet"}
POWER_CHOICES = {"Alle": 0, "ab 11 kW": 11, "ab 22 kW": 22, "ab 50 kW": 50, "ab 150 kW": 150}
PLUG_CHOICES = [None, "CCS", "Type 2", "Type 2 cable", "CHAdeMO", "Schuko", "MCS"]
PLUG_NAMES = {None: "Alle Stecker", "Type 2": "Typ 2", "Type 2 cable": "Typ 2 mit Kabel", "Type 1": "Typ 1",
              "CEE 3-pin": "CEE 3-polig", "CEE 5-pin": "CEE 5-polig"}
TYPE_NAMES = {"Cities": "Städte", "Counties, many electric cars": "Landkreise, viele E-Autos",
              "Counties, few electric cars": "Landkreise, wenige E-Autos", "Counties, medium": "Landkreise, mittel"}
SPEEDS = [
    (150, "Ultraschnell", "#0f766e"),
    (23, "Schnell", "#14b8a6"),
    (0, "Normal", "#94a3b8"),
]
SOURCES = ("Daten: Bundesnetzagentur (CC BY 4.0), Destatis, KBA · Grenzen: © GeoBasis-DE / BKG 2026 "
           "(dl-de/by-2-0)")
STYLE = """
<style>
.block-container {padding-top: 2rem; max-width: 760px;}
h1.title {font-size: 1.7rem; margin: 0 0 .2rem 0;}
p.subtitle {color: #6b7280; margin: 0 0 1rem 0;}
.card {background: #fff; border: 1px solid #e5e7eb; border-radius: 14px; padding: 12px 14px; margin-bottom: 0;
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

st.set_page_config(page_title="Laden in der Nähe", layout="centered")
st.markdown(STYLE, unsafe_allow_html=True)
favorites_store = components.declare_component("favorites", path=str(Path(__file__).parent / "favorites"))


@st.cache_data(show_spinner=False)
def load_stations(version):
    stations = pd.read_csv(ASSETS / "stations.csv.gz", dtype={"postcode": str})
    prices = ASSETS / "prices.csv"  # optional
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
        if score is None:
            feature["properties"]["color"] = [200, 204, 204, 160]
        else:
            r, g, b, _ = colormap(min(max((score - 0.2) / 0.7, 0), 1))
            feature["properties"]["color"] = [int(255 * r), int(255 * g), int(255 * b), 190]
        feature["properties"].setdefault("rank", "–")
    return data


def version(name):
    """Änderungszeit der Datei, damit der Cache neu lädt."""
    return (ASSETS / name).stat().st_mtime


def speed(kw):
    """Bezeichnung und Farbe für eine Leistung."""
    for limit, label, color in SPEEDS:
        if kw >= limit:
            return label, color
    return SPEEDS[-1][1:]


def rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def german(number, decimals=1):
    """Zahl mit deutschem Komma."""
    return f"{number:,.{decimals}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def plug_name(plug):
    return PLUG_NAMES.get(plug, plug)


def card(row, chosen=False):
    """Eine Ladesäule als Karte."""
    label, color = speed(row["max_kw"])
    kw = german(row["max_kw"], 0 if float(row["max_kw"]).is_integer() else 1)
    chips = [f'<span class="power" style="background:{color}">{kw} kW · {label}</span>']
    chips += [f"<span>{escape(plug_name(plug))}</span>" for plug in str(row["plugs"]).split(", ")
              if plug and plug != "nan"]
    if row["n_points"] > 1:
        chips.append(f"<span>{row['n_points']:.0f} Ladepunkte</span>")
    if row["opening_hours"]:
        chips.append(f"<span>{row['opening_hours']}</span>")
    if row["card"]:
        chips.append("<span>Bankkarte</span>")
    if "price" in row and pd.notna(row["price"]):
        chips.append(f"<span>{escape(str(row['price']))}</span>")
    return f"""
<div class="card{' chosen' if chosen else ''}">
  {f'<div class="km">{german(row["km"])}<small>km</small></div>' if pd.notna(row["km"]) else ''}
  <div class="info">
    <div class="operator">{escape(str(row['operator']))}</div>
    <div class="address">{escape(str(row['address']))}, {escape(str(row['city']))}</div>
    <div class="chips">{''.join(chips)}</div>
  </div>
  <a class="route" href="{route_url(row['lat'], row['lon'])}" target="_blank">Route</a>
</div>"""


def toggle_favorite(station_id):
    """Säule merken oder wieder entfernen."""
    favorites = list(st.session_state.favorites or [])
    if station_id in favorites:
        favorites.remove(station_id)
    else:
        favorites.append(station_id)
    st.session_state.favorites = favorites


def show_cards(rows, chosen_id=None):
    """Karten untereinander, jede mit Merken-Knopf."""
    favorites = st.session_state.favorites or []
    for _, row in rows.iterrows():
        station_id = int(row["station_id"])
        st.markdown(card(row, station_id == chosen_id), unsafe_allow_html=True)
        saved = station_id in favorites
        st.button("Gemerkt" if saved else "Merken", key=f"fav_{station_id}", type="tertiary",
                  icon=":material/star:" if saved else ":material/star_border:",
                  on_click=toggle_favorite, args=(station_id,))


stations = load_stations(version("stations.csv.gz"))
places = load_places(version("places.csv.gz"))

# Favoriten aus dem Browser laden und Änderungen dort speichern
if "favorites" not in st.session_state:
    st.session_state.favorites = None
stored = favorites_store(save=st.session_state.favorites, key="favorites_store", default=None)
if st.session_state.favorites is None and stored is not None:
    st.session_state.favorites = [int(station_id) for station_id in stored]

st.markdown('<h1 class="title">Laden in der Nähe</h1>', unsafe_allow_html=True)
find_tab, build_tab = st.tabs(["Ladesäule finden", "Wo fehlen Ladesäulen?"])

# nächste Ladesäulen finden
with find_tab:
    start = st.segmented_control("Suche ab", ["Mein Standort", "Ort", "Favoriten"], default="Mein Standort",
                                 label_visibility="collapsed")
    origin = None
    if start == "Favoriten":
        saved = stations[stations["station_id"].isin(st.session_state.favorites or [])]
        if saved.empty:
            st.info("Noch keine Favoriten. Tippe bei einer Ladesäule auf „Merken“.")
        else:
            show_cards(saved.assign(km=float("nan")).sort_values(["city", "address"]))
    elif start == "Ort":
        place = st.selectbox("Ort", places["label"], index=None, placeholder="Stadt oder Gemeinde, z. B. Stuttgart",
                             label_visibility="collapsed")
        if place:
            origin = places.loc[places["label"] == place].iloc[0][["lat", "lon"]]
    else:
        button, text = st.columns([1, 9], vertical_alignment="center")
        with button:
            position = streamlit_geolocation()
        if position and position.get("latitude") is not None:
            origin = pd.Series({"lat": position["latitude"], "lon": position["longitude"]})
            text.caption(f"Dein Standort (± {position.get('accuracy') or 0:.0f} m)")
        else:
            text.caption("Meinen Standort verwenden")

    if start != "Favoriten":
        with st.expander("Filter"):
            min_kw = POWER_CHOICES[st.segmented_control("Leistung", list(POWER_CHOICES), default="Alle",
                                                        help="11–22 kW: einige Stunden (beim Einkaufen, über "
                                                             "Nacht). Ab 50 kW: Schnellladen, etwa 20–40 Minuten "
                                                             "unterwegs.")
                                   or "Alle"]
            plug = st.selectbox("Stecker", PLUG_CHOICES, format_func=plug_name,
                                help="Die meisten neuen E-Autos: CCS zum Schnellladen, Typ 2 zum normalen Laden.")
            limit = st.segmented_control("Anzeigen", [10, 20, 50], default=10,
                                         format_func=lambda n: f"{n} nächste") or 10

    if start == "Favoriten":
        pass
    elif origin is None:
        st.info("Tippe auf den Standort-Knopf, um in deiner Nähe zu suchen, oder wähle einen Ort.")
    else:
        nearest = nearest_stations(stations, origin["lat"], origin["lon"], min_kw=min_kw, plug=plug, limit=limit)
        if nearest.empty:
            st.warning("Keine Ladesäule passt zu diesen Filtern.")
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
            tooltip = {"text": "{operator}\n{max_kw} kW"}
            event = st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_style="light",
                                             tooltip=tooltip),
                                    height=330, on_select="rerun", selection_mode="single-object",
                                    key="charger_map")
            legend = "".join(f'<span style="background:{color}"></span>{label}' for _, label, color in SPEEDS)
            st.markdown(f'<div class="legend" style="font-size:.8rem;color:#6b7280">{legend}'
                        f'<span style="background:#2563eb"></span>Du</div>', unsafe_allow_html=True)

            chosen = event.selection.get("objects", {}).get("stations", []) if event else []
            chosen_id = chosen[0]["station_id"] if chosen else None
            if chosen_id is not None:  # angetippte Säule zuerst
                nearest = pd.concat([nearest[nearest["station_id"] == chosen_id],
                                     nearest[nearest["station_id"] != chosen_id]])
            show_cards(nearest, chosen_id)
            if "price" not in nearest:
                st.caption("Preise stehen noch nicht im Ladesäulenregister. Betreiber müssen sie nach der "
                           "EU-Verordnung AFIR veröffentlichen; sie kommen in einer späteren Version dazu.")
            st.caption("Entfernung in Luftlinie. Öffnungszeiten und Bezahlung laut Angabe der Betreiber.")

# wo fehlen Ladesäulen?
with build_tab:
    st.markdown("Wo werden neue Ladesäulen am dringendsten gebraucht? Jeder Kreis bekommt eine Priorität aus "
                "drei Lücken: fehlende Ladeleistung bis 2028, Leistung pro E-Auto im Vergleich mit ähnlichen "
                "Kreisen und Anteil der Menschen, die mehr als 10 km von der nächsten Schnellladesäule entfernt "
                "wohnen. **Rot = hier zuerst bauen.** Graue Kreise haben viele Firmenzulassungen und werden nicht "
                "bewertet.")
    districts = load_districts(version("districts.geojson"))
    ranking = pd.DataFrame([f["properties"] for f in districts["features"] if f["properties"].get("score") is not None])
    ranked = ranking["unit_name"].nunique()
    layer = pdk.Layer("GeoJsonLayer", districts, get_fill_color="properties.color", get_line_color=[255, 255, 255],
                      line_width_min_pixels=0.5, pickable=True)
    tooltip = {"html": "<b>{name}</b><br>Platz {rank} von " + str(ranked) + "<br>Priorität {score}"
                       "<br>kW pro E-Auto {kw_per_ev}<br>Anteil &gt; 10 km bis zur Schnellladesäule {far_share}"}
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=pdk.ViewState(latitude=51.15, longitude=10.4,
                                                                              zoom=4.9),
                             map_style="light", tooltip=tooltip), height=520)
    top = ranking.drop_duplicates("unit_name").sort_values("rank").head(15)
    top = top.assign(type=top["type"].map(TYPE_NAMES).fillna(top["type"]), far_share=100 * top["far_share"])
    st.markdown("**Die 15 Kreise mit der höchsten Priorität**")
    st.dataframe(top[["rank", "unit_name", "type", "score", "kw_per_ev", "far_share"]], hide_index=True,
                 width="stretch", column_config={
                     "rank": "Platz", "unit_name": "Kreis", "type": "Kreistyp",
                     "score": st.column_config.NumberColumn("Priorität", format="%.2f"),
                     "kw_per_ev": st.column_config.NumberColumn("kW pro E-Auto", format="%.1f"),
                     "far_share": st.column_config.NumberColumn("> 10 km bis Schnelllader", format="%.0f %%")})

st.markdown(f'<p style="font-size:.7rem;color:#9ca3af;margin-top:2rem">{SOURCES}</p>', unsafe_allow_html=True)
