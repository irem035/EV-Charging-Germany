"""Official boundaries of Germany, its federal states and districts for maps.

Source: VG2500 (1:2,500,000) of the Bundesamt für Kartographie und Geodäsie (BKG), status 1 January 2026,
licence Datenlizenz Deutschland – Namensnennung – Version 2.0 (© GeoBasis-DE / BKG 2026).
The file is in UTM zone 32N; it is converted to longitude / latitude like the charging stations.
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
ASPECT = 1.6  # roughly corrects the map shape at German latitudes when plotting longitude / latitude

_to_lonlat = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)


def signed_area(ring):
    """Shoelace formula: negative for clockwise rings (outer boundaries in shapefiles), positive for holes."""
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def load(level):
    """List of areas, each a dict with ars (key), name, type, area and rings (list of N x 2 arrays: lon, lat).

    Only land areas are kept (GF = 9 in VG2500); lakes and the sea are left out. Holes (a city inside a county)
    are dropped: the areas are sorted from large to small, so the city is drawn on top of the county.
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
                if signed_area(ring) < 0:  # outer boundary; holes are left out
                    rings.append(ring)
            size = sum(-signed_area(ring) for ring in rings)
            areas.append({"ars": record["ARS"], "name": record["GEN"], "type": record["BEZ"], "area": size,
                          "rings": rings})
    return sorted(areas, key=lambda area: area["area"], reverse=True)


def draw(ax, level, facecolor="none", edgecolor="#7f8c8d", linewidth=0.5, zorder=1, colors=None):
    """Draw the boundaries of one level on a matplotlib axis (longitude / latitude).

    colors: optional dict ars -> colour to fill each area; areas without a colour get facecolor.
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
    """An empty map of Germany with state borders (and district borders if wanted)."""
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
    """Side for each label ('right' or 'left') so that labels of nearby places do not overlap.

    A label is approximated as a box in degrees: char_lon per character wide, height_lat high.
    Each label goes to the preferred side unless it would overlap an earlier label; then it goes to the other.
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
    """Colour per district key (ars) from a value per car unit, for draw(colors=...).

    The project uses car units (districts as the KBA counts cars, see load_districts.py) and 2024 boundaries;
    VG2500 has the 2026 boundaries, where Hanau (06415) is a district of its own. Hanau gets the colour of
    the Main-Kinzig-Kreis (06435), which it belonged to in 2024.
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
    """A place name in a small white box next to a dot, readable on top of coloured areas."""
    dx, align = (6, "left") if side == "right" else (-6, "right")
    ax.annotate(text, (lon, lat), xytext=(dx, 4), textcoords="offset points", fontsize=7, zorder=6, ha=align,
                bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#566573", "lw": 0.4, "alpha": 0.9})
    ax.plot(lon, lat, "o", color="#1c2833", markersize=2.5, zorder=6)
