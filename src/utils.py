"""Kleine Hilfsfunktionen, die mehrere Skripte nutzen. Die Tests prüfen sie direkt."""

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

EARTH_RADIUS_KM = 6371.0


def german_number(series):
    """Macht aus Text mit Komma eine Zahl: '48,442398' -> 48.442398. Leer oder ungültig -> leer (NaN)."""
    text = series.map(lambda value: value.replace(",", ".").strip() if isinstance(value, str) else value)
    return pd.to_numeric(text, errors="coerce").astype(float)


def nearest_km(targets, sources):
    """Für jeden Punkt in sources: Luftlinie in km zum nächsten Punkt in targets.

    Beide Tabellen brauchen die Spalten lat (Breitengrad) und lon (Längengrad).
    """
    tree = BallTree(np.radians(targets[["lat", "lon"]].to_numpy()), metric="haversine")
    distance, _ = tree.query(np.radians(sources[["lat", "lon"]].to_numpy()), k=1)
    return distance[:, 0] * EARTH_RADIUS_KM


def priority_score(signals, weights=None):
    """Berechnet die Priorität aus mehreren Signalen.

    Jedes Signal wird in einen Rang von 0 bis 1 umgerechnet (1 = größte Lücke aller Kreise). Die Priorität ist
    der Durchschnitt dieser Ränge.
    signals: Name -> Werte pro Kreis (höher = größere Lücke)
    weights: Name -> Gewicht. None heißt: alle gleich wichtig. Die Gewichte müssen zusammen 1 ergeben.
    Gibt (Priorität, Ränge) zurück.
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
