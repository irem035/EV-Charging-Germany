"""Hilfsfunktionen für mehrere Skripte."""

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

EARTH_RADIUS_KM = 6371.0


def german_number(series):
    """Text mit Komma in Zahl: '48,44' -> 48.44."""
    text = series.map(lambda value: value.replace(",", ".").strip() if isinstance(value, str) else value)
    return pd.to_numeric(text, errors="coerce").astype(float)


def nearest_km(targets, sources):
    """Luftlinie in km zum jeweils nächsten Punkt."""
    tree = BallTree(np.radians(targets[["lat", "lon"]].to_numpy()), metric="haversine")
    distance, _ = tree.query(np.radians(sources[["lat", "lon"]].to_numpy()), k=1)
    return distance[:, 0] * EARTH_RADIUS_KM


def priority_score(signals, weights=None):
    """Priorität = gewichteter Durchschnitt der Ränge (0 bis 1) aller Lücken."""
    if weights is None:
        weights = {name: 1 / len(signals) for name in signals}
    if set(weights) != set(signals):
        raise ValueError(f"weights {sorted(weights)} do not match signals {sorted(signals)}")
    if any(value < 0 for value in weights.values()) or not np.isclose(sum(weights.values()), 1):
        raise ValueError("weights must be >= 0 and add up to 1")
    percentiles = pd.DataFrame({name: values.rank(pct=True) for name, values in signals.items()})
    score = sum(percentiles[name] * weight for name, weight in weights.items())
    return score, percentiles
