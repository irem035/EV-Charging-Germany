"""Kleine Hilfsfunktionen für mehrere Skripte. Sie brauchen keine Daten, deshalb können die Tests sie direkt prüfen."""

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

EARTH_RADIUS_KM = 6371.0


def german_number(series):
    """Deutsches Dezimalkomma in eine Zahl: '48,442398' -> 48.442398; leer oder ungültig -> NaN."""
    text = series.map(lambda value: value.replace(",", ".").strip() if isinstance(value, str) else value)
    return pd.to_numeric(text, errors="coerce").astype(float)


def nearest_km(targets, sources):
    """Entfernung in km von jedem Ausgangspunkt zum nächsten Zielpunkt (Haversine auf einer Kugel).

    Beide Tabellen brauchen die Spalten lat und lon in Grad.
    """
    tree = BallTree(np.radians(targets[["lat", "lon"]].to_numpy()), metric="haversine")
    distance, _ = tree.query(np.radians(sources[["lat", "lon"]].to_numpy()), k=1)
    return distance[:, 0] * EARTH_RADIUS_KM


def priority_score(signals, weights=None):
    """Jedes Signal in ein Perzentil umwandeln (1 = größte Lücke) und den gewichteten Mittelwert zurückgeben.

    signals: dict Name -> Series (höherer Wert = größere Lücke), alle mit demselben Index.
    weights: dict Name -> Gewicht; None heißt gleiche Gewichte. Gewichte müssen >= 0 sein und zusammen 1 ergeben.
    Gibt (score, percentiles) zurück; percentiles ist ein DataFrame mit einer Spalte pro Signal.
    """
    if weights is None:
        weights = {name: 1 / len(signals) for name in signals}
    if set(weights) != set(signals):
        raise ValueError(f"weights {sorted(weights)} do not match signals {sorted(signals)}")
    if any(value < 0 for value in weights.values()) or not np.isclose(sum(weights.values()), 1):
        raise ValueError("weights must be >= 0 and add up to 1")
    percentiles = pd.DataFrame({name: values.rank(pct=True) for name, values in signals.items()})
    score = sum(percentiles[name] * weight for name, weight in weights.items())
    return score, percentiles
