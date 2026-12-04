"""Zeichnet Karten mit den echten Grenzen von Deutschland, den Bundesländern und den Kreisen.

Die Grenzen kommen vom Bundesamt für Kartographie und Geodäsie (BKG), Datei VG2500, Stand 1. Januar 2026,
Lizenz dl-de/by-2-0 (© GeoBasis-DE / BKG 2026). Die Koordinaten werden in Längen- und Breitengrad umgerechnet,
damit sie zu den Ladesäulen passen.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import shapefile
from matplotlib.collections import PolyCollection
from pyproj import Transformer

BOUNDARY_DIR = Path("data/raw/vg2500/vg2500")
LEVELS = {"country": "STA", "states": "LAN", "districts": "KRS"}
ATTRIBUTION = "Boundaries: © GeoBasis-DE / BKG 2026 (dl-de/by-2-0)"
ASPECT = 1.6  # damit Deutschland auf der Karte nicht gestaucht aussieht

_to_lonlat = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)


def signed_area(ring):
    """Fläche einer Grenzlinie mit Vorzeichen: negativ bei einer Außengrenze, positiv bei einem Loch."""
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def load(level):
    """Lädt alle Gebiete einer Ebene (Land, Bundesländer oder Kreise) mit Name, Nummer und Grenzlinien.

    Seen und Meer fallen weg. Liegt eine Stadt mitten in einem Landkreis, hat der Landkreis dort ein Loch.
    Das Loch wird weggelassen und die Gebiete von groß nach klein sortiert. So wird die Stadt über den
    Landkreis gezeichnet und ist trotzdem zu sehen.
    """
    path = BOUNDARY_DIR / f"VG2500_{LEVELS[level]}.shp"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: download VG2500 from the BKG (see README)")
    areas = []
    with shapefile.Reader(str(path)) as reader:
        for shape_record in reader.iterShapeRecords():
            record = shape_record.record.as_dict()
            if record["GF"] != 9:
                continue
            shape = shape_record.shape
            starts = list(shape.parts) + [len(shape.points)]
            rings = []
            for start, end in zip(starts[:-1], starts[1:]):
                x, y = np.array(shape.points[start:end]).T
                lon, lat = _to_lonlat.transform(x, y)
                ring = np.column_stack([lon, lat])
                if signed_area(ring) < 0:  # nur Außengrenzen behalten, Löcher weglassen
                    rings.append(ring)
            size = sum(-signed_area(ring) for ring in rings)
            areas.append({"ars": record["ARS"], "name": record["GEN"], "type": record["BEZ"], "area": size,
                          "rings": rings})
    return sorted(areas, key=lambda area: area["area"], reverse=True)


def draw(ax, level, facecolor="none", edgecolor="#7f8c8d", linewidth=0.5, zorder=1, colors=None):
    """Zeichnet die Grenzen einer Ebene in ein Diagramm.

    colors: Farbe pro Gebiet (optional). Gebiete ohne eigene Farbe bekommen facecolor.
    """
    polygons, faces = [], []
    for area in load(level):
        for ring in area["rings"]:
            polygons.append(ring)
            faces.append(colors.get(area["ars"], facecolor) if colors else facecolor)
    ax.add_collection(PolyCollection(polygons, facecolors=faces, edgecolors=edgecolor, linewidths=linewidth,
                                     zorder=zorder))
    ax.autoscale_view()


def base_map(figsize=(8, 10), district_lines=False):
    """Eine leere Deutschlandkarte mit Ländergrenzen (und auf Wunsch Kreisgrenzen)."""
    fig, ax = plt.subplots(figsize=figsize)
    draw(ax, "country", facecolor="#f4f6f6", edgecolor="#566573", linewidth=0.8, zorder=0)
    if district_lines:
        draw(ax, "districts", edgecolor="#d5d8dc", linewidth=0.25, zorder=1)
    draw(ax, "states", edgecolor="#808b96", linewidth=0.6, zorder=3)
    style(ax)
    return fig, ax


def style(ax):
    ax.set_aspect(ASPECT)
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    ax.annotate(ATTRIBUTION, (0.0, 0.0), xycoords="axes fraction", fontsize=6, color="#808b96")


def label_sides(points, texts, char_lon=0.1, height_lat=0.12, prefer="right"):
    """Entscheidet für jeden Ortsnamen, ob er rechts oder links vom Punkt steht.

    Ziel: Namen von Orten, die nah beieinander liegen, sollen sich nicht überdecken. Jeder Name kommt auf die
    bevorzugte Seite. Würde er dort einen anderen Namen überdecken, kommt er auf die andere Seite.
    """
    boxes, sides = [], []
    for (lon, lat), text in zip(points, texts):
        width = len(text) * char_lon
        for side in (prefer, "left" if prefer == "right" else "right"):
            box = (lon, lon + width) if side == "right" else (lon - width, lon)
            overlaps = any(box[0] < other[1] and other[0] < box[1] and abs(lat - other_lat) < height_lat
                           for other, other_lat in boxes)
            if not overlaps:
                break
        boxes.append((box, lat))
        sides.append(side)
    return sides


def colors_by_car_unit(connection, values, cmap, vmin, vmax):
    """Macht aus einem Wert pro Kreis eine Farbe pro Kreis, für draw(colors=...).

    Die Karte hat schon die Grenzen von 2026, in denen Hanau ein eigener Kreis ist. Im Projekt zählt Hanau noch
    zum Main-Kinzig-Kreis (Stand 2024), deshalb bekommt Hanau dessen Farbe.
    """
    import pandas as pd

    mapping = pd.read_sql("SELECT ars, car_unit FROM districts", connection).set_index("ars")["car_unit"]
    mapping["06415"] = mapping.get("06435")
    colormap = plt.get_cmap(cmap)
    colors = {}
    for ars, unit in mapping.items():
        value = values.get(unit)
        if value is not None and not np.isnan(value):
            colors[ars] = colormap((min(max(value, vmin), vmax) - vmin) / (vmax - vmin))
    return colors


def label(ax, lon, lat, text, side="right"):
    """Ein Ortsname in einem kleinen weißen Kasten neben einem Punkt, gut lesbar auf farbigen Flächen."""
    dx, align = (6, "left") if side == "right" else (-6, "right")
    ax.annotate(text, (lon, lat), xytext=(dx, 4), textcoords="offset points", fontsize=7, zorder=6, ha=align,
                bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#566573", "lw": 0.4, "alpha": 0.9})
    ax.plot(lon, lat, "o", color="#1c2833", markersize=2.5, zorder=6)
