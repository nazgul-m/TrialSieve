"""The patient's place: a ZIP code or a city, cached, and a network blip never remembered as 'no such place'."""
import json

import pytest

from app import geo


def places(*rows, name="San Francisco"):
    return {"place name": name, "state abbreviation": "CA",
            "places": [{"place name": n, "latitude": str(lat), "longitude": str(lon), "post code": z}
                       for n, lat, lon, z in rows]}


def test_a_city_is_the_middle_of_its_own_zip_codes(tmp_path, monkeypatch):
    answer = places(("San Francisco", 37.7848, -122.7278, "94101"),  # PO boxes share one placeholder point
                    ("San Francisco", 37.7848, -122.7278, "94119"),
                    ("San Francisco", 37.7848, -122.7278, "94120"),
                    ("San Francisco", 37.7813, -122.4167, "94102"),
                    ("San Francisco", 37.7725, -122.4147, "94103"),
                    ("San Francisco", 37.7915, -122.4018, "94104"),
                    ("South San Francisco", 37.6574, -122.4235, "94080"))  # a looser match the service adds
    asked = []
    monkeypatch.setattr(geo, "_fetch", lambda url: asked.append(url) or answer)
    cache = tmp_path / "places.json"
    place = geo.lookup_city("San Francisco", "California", cache_path=cache)
    assert (place.city, place.state, place.zip_code) == ("San Francisco", "CA", "")
    assert place.lon == pytest.approx(-122.4157, abs=0.01)  # not pulled out to sea by the placeholder
    assert asked == ["https://api.zippopotam.us/us/ca/san%20francisco"]
    assert geo.lookup_city("san francisco", "CA", cache_path=cache) == place and len(asked) == 1


def test_a_network_failure_is_not_cached_but_an_unknown_zip_is(tmp_path, monkeypatch):
    cache = tmp_path / "zips.json"
    monkeypatch.setattr(geo, "_fetch", lambda url: None)  # Wi-Fi down
    with pytest.raises(geo.PlaceServiceDown):
        geo.lookup_zip("11215", cache_path=cache)
    assert not cache.exists() or "11215" not in json.loads(cache.read_text())
    monkeypatch.setattr(geo, "_fetch", lambda url: {})  # the service says: no such ZIP
    assert geo.lookup_zip("00000", cache_path=cache) is None
    assert json.loads(cache.read_text()) == {"00000": None}


@pytest.mark.parametrize("typed, expected", [
    ("11215", ("11215", "", "")),
    ("Brooklyn, NY 11215", ("11215", "", "")),
    ("Brooklyn, NY", ("", "Brooklyn", "NY")),
    ("Austin, Texas", ("", "Austin", "TX")),
    ("Salt Lake City Utah", ("", "Salt Lake City", "UT")),
    ("Brooklyn", ("", "Brooklyn", "")),
])
def test_the_place_box_takes_a_zip_or_a_city(typed, expected):
    assert geo.parse_location(typed) == expected
