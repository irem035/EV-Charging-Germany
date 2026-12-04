"""Tests für die Suchlogik der App (app/logic.py). Sie brauchen keine Daten."""

import pandas as pd
import pytest

from logic import group_sites, haversine_km, nearest_stations, route_url, short_plugs


@pytest.fixture
def stations():
    # Drei Ladesäulen nördlich der Stuttgarter Innenstadt (48.7758, 9.1829), etwa 1, 5 und 20 km entfernt
    return pd.DataFrame({
        "station_id": [1, 2, 3],
        "lat": [48.7848, 48.8208, 48.9558],
        "lon": [9.1829, 9.1829, 9.1829],
        "max_kw": [22.0, 150.0, 300.0],
        "plugs": ["Type 2", "CCS, Type 2", "CCS"],
    })


def test_short_plugs():
    text = "AC Typ 2 Steckdose, DC Fahrzeugkupplung Typ Combo 2 (CCS), AC Typ 2 Steckdose"
    assert short_plugs(text) == ["CCS", "Type 2"]
    assert short_plugs(None) == []
    assert short_plugs("Unknown plug") == ["Unknown plug"]


def test_haversine_same_point_is_zero():
    assert haversine_km(48.0, 9.0, [48.0], [9.0])[0] == pytest.approx(0)


def test_haversine_one_degree_latitude_is_about_111_km():
    assert haversine_km(48.0, 9.0, [49.0], [9.0])[0] == pytest.approx(111.2, abs=0.2)


def test_nearest_first(stations):
    result = nearest_stations(stations, 48.7758, 9.1829)
    assert result["station_id"].tolist() == [1, 2, 3]
    assert result["km"].is_monotonic_increasing
    assert result["km"].iloc[0] == pytest.approx(1.0, abs=0.05)


def test_filter_by_power(stations):
    assert nearest_stations(stations, 48.7758, 9.1829, min_kw=150)["station_id"].tolist() == [2, 3]


def test_filter_by_plug(stations):
    assert nearest_stations(stations, 48.7758, 9.1829, plug="CCS")["station_id"].tolist() == [2, 3]
    assert nearest_stations(stations, 48.7758, 9.1829, plug="Type 2")["station_id"].tolist() == [1, 2]


def test_limit_and_max_distance(stations):
    assert len(nearest_stations(stations, 48.7758, 9.1829, limit=1)) == 1
    assert nearest_stations(stations, 48.7758, 9.1829, max_km=10)["station_id"].tolist() == [1, 2]


def test_no_match_gives_empty_table(stations):
    assert nearest_stations(stations, 48.7758, 9.1829, plug="CHAdeMO").empty


def test_limit_must_be_positive(stations):
    with pytest.raises(ValueError):
        nearest_stations(stations, 48.7758, 9.1829, limit=0)


def test_route_url_points_to_the_station():
    url = route_url(48.775556, 9.182778)
    assert url == "https://www.google.com/maps/dir/?api=1&destination=48.77556,9.18278"


def test_group_sites_merges_stations_at_the_same_address():
    stations = pd.DataFrame({
        "station_id": [1, 2, 3],
        "operator": ["A", "A", "B"],
        "address": ["Hauptstraße 1", "Hauptstr. 1", "Hauptstraße 1"],
        "city": ["X", "X", "X"],
        "lat": [48.10001, 48.10002, 48.10001],
        "lon": [9.0, 9.0, 9.0],
        "max_kw": [22.0, 150.0, 11.0],
        "n_points": [2, 4, 1],
        "plugs": ["Type 2", "CCS", "Type 2"],
    })
    sites = group_sites(stations).set_index("operator")
    assert len(sites) == 2  # verschiedene Betreiber bleiben getrennt
    assert sites.loc["A", "max_kw"] == 150.0
    assert sites.loc["A", "n_points"] == 6
    assert sites.loc["A", "stations"] == 2
    assert sites.loc["A", "plugs"] == "CCS, Type 2"
