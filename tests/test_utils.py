"""Tests für die gemeinsamen Hilfsfunktionen in src/utils.py. Sie brauchen keine Daten."""

import math

import numpy as np
import pandas as pd
import pytest

from utils import german_number, nearest_km, priority_score


def test_german_number_reads_decimal_comma():
    values = german_number(pd.Series(["48,442398", " 22 ", "150,0"]))
    assert values.tolist() == [48.442398, 22.0, 150.0]


def test_german_number_turns_empty_and_text_into_nan():
    values = german_number(pd.Series(["", "unbekannt", None]))
    assert values.isna().all()


def test_german_number_keeps_numbers():
    assert german_number(pd.Series([11.0, 22])).tolist() == [11.0, 22.0]


def test_nearest_km_berlin_to_munich():
    # Brandenburger Tor in Berlin und Marienplatz in München liegen etwa 504 km Luftlinie auseinander
    munich = pd.DataFrame({"lat": [48.1374], "lon": [11.5755]})
    berlin = pd.DataFrame({"lat": [52.5163], "lon": [13.3777]})
    assert nearest_km(munich, berlin)[0] == pytest.approx(504, abs=3)


def test_nearest_km_picks_the_closest_target():
    targets = pd.DataFrame({"lat": [50.0, 52.0], "lon": [8.0, 13.0]})
    sources = pd.DataFrame({"lat": [52.0, 50.0], "lon": [13.0, 8.0]})
    assert np.allclose(nearest_km(targets, sources), [0, 0])


def test_priority_score_equal_weights_is_mean_of_percentiles():
    signals = {"a": pd.Series([1, 2, 3, 4]), "b": pd.Series([4, 3, 2, 1])}
    score, percentiles = priority_score(signals)
    assert np.allclose(score, percentiles.mean(axis=1))
    assert score.between(0, 1).all()


def test_priority_score_largest_gap_gets_highest_score():
    signals = {"a": pd.Series([0.1, 0.5, 0.9]), "b": pd.Series([1, 5, 9])}
    score, _ = priority_score(signals)
    assert score.idxmax() == 2 and math.isclose(score.max(), 1.0)


def test_priority_score_uses_weights():
    signals = {"a": pd.Series([1, 2]), "b": pd.Series([2, 1])}
    score, _ = priority_score(signals, {"a": 1.0, "b": 0.0})
    assert score.tolist() == [0.5, 1.0]


@pytest.mark.parametrize("weights", [{"a": 0.5, "b": 0.6}, {"a": -0.5, "b": 1.5}, {"a": 1.0}])
def test_priority_score_refuses_bad_weights(weights):
    signals = {"a": pd.Series([1, 2]), "b": pd.Series([2, 1])}
    with pytest.raises(ValueError):
        priority_score(signals, weights)
