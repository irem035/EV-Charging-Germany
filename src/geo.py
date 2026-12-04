"""Amtliche Grenzen von Deutschland, den Bundesländern und Kreisen für Karten.

Quelle: VG2500 (1:2.500.000) des Bundesamts für Kartographie und Geodäsie (BKG), Stand 1. Januar 2026,
Lizenz Datenlizenz Deutschland – Namensnennung – Version 2.0 (© GeoBasis-DE / BKG 2026).
Die Datei ist in UTM Zone 32N; sie wird wie die Ladesäulen in Längen- und Breitengrad umgerechnet.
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
ASPECT = 1.6  # korrigiert grob die Kartenform in deutschen Breiten, wenn Längen- / Breitengrad gezeichnet werden

_to_lonlat = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)


def signed_area(ring):
    """Gaußsche Trapezformel: negativ für Ringe im Uhrzeigersinn (Außengrenzen in Shapefiles), positiv für Löcher."""
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def load(level):
    """Liste der Gebiete, je ein dict mit ars (Schlüssel), name, type, area und rings (Liste von N x 2 Arrays: lon, lat).

    Nur Landflächen bleiben (GF = 9 in VG2500); Seen und Meer fallen weg. Löcher (eine Stadt in einem Landkreis)
    werden weggelassen: Die Gebiete sind von groß nach klein sortiert, so wird die Stadt über den Landkreis gezeichnet.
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
                if signed_area(ring) < 0:  # Außengrenze; Löcher fallen weg
                    rings.append(ring)
            size = sum(-signed_area(ring) for ring in rings)
            areas.append({"ars": record["ARS"], "name": record["GEN"], "type": record["BEZ"], "area": size,
                          "rings": rings})
    return sorted(areas, key=lambda area: area["area"], reverse=True)


def draw(ax, level, facecolor="none", edgecolor="#7f8c8d", linewidth=0.5, zorder=1, colors=None):
    """Die Grenzen einer Ebene auf eine matplotlib-Achse zeichnen (Längen- / Breitengrad).

    colors: optionales dict ars -> Füllfarbe pro Gebiet; Gebiete ohne Farbe bekommen facecolor.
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
    """Seite für jede Beschriftung ('right' oder 'left'), damit sich Namen naher Orte nicht überdecken.

    Eine Beschriftung wird als Kasten in Grad angenähert: char_lon pro Zeichen breit, height_lat hoch.
    Jede Beschriftung kommt auf die bevorzugte Seite, außer sie würde eine frühere überdecken; dann auf die andere.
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
    """Farbe pro Kreisschlüssel (ars) aus einem Wert pro car unit, für draw(colors=...).

    Das Projekt nutzt car units (Kreise so, wie das KBA Autos zählt, siehe load_districts.py) und die Grenzen
    von 2024; VG2500 hat die Grenzen von 2026, in denen Hanau (06415) ein eigener Kreis ist. Hanau bekommt die
    Farbe des Main-Kinzig-Kreises (06435), zu dem es 2024 gehörte.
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
