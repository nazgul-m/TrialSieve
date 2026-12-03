"""Turn a patient's ZIP code (or city and state) into coordinates, and measure distance to a site.

Workstream 3 owns the distance filter. The rule is the same as for age and sex:
distance decides whether a patient can take part, so it is arithmetic in code,
never a model's opinion.

Lookups use the free Zippopotam.us service (no key, no account) and cache every
answer to a JSON file, so a demo runs offline once the places it needs have been
seen. A place that does not exist is remembered as unknown; a network failure is
not, so a Wi-Fi blip does not make a good ZIP fail later. If a lookup fails the
caller gets None and the app asks for the place again instead of guessing.
"""
from __future__ import annotations

import json
import math
import re
import statistics
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ZIP_API = "https://api.zippopotam.us/us/"
USER_AGENT = "trialsieve-class-project/0.1"
CACHE = Path(__file__).resolve().parent.parent / "data" / "zip_cache.json"
EARTH_MILES = 3958.7613

STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "PR": "Puerto Rico", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
    "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}
_STATE_BY_NAME = {name.lower(): code for code, name in STATES.items()}


class PlaceServiceDown(OSError):
    """The place lookup service could not be reached (network trouble), so nothing is known."""


@dataclass(frozen=True)
class Place:
    zip_code: str  # empty when the place came from a city name
    city: str
    state: str
    lat: float
    lon: float

    def label(self) -> str:
        return f"{self.city}, {self.state} {self.zip_code}".strip()


def state_code(text: str | None) -> str:
    """'NY', 'ny' or 'New York' to 'NY'; '' when it is not a US state."""
    text = " ".join((text or "").replace(".", "").split())
    if text.upper() in STATES:
        return text.upper()
    return _STATE_BY_NAME.get(text.lower(), "")


def _load_cache(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def _save_cache(path: Path, cache: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cache, indent=1, sort_keys=True))
    except OSError:
        pass  # a demo must not fail because the cache is unwritable


def _fetch(url: str) -> dict | None:
    """The service's answer; {} when it says the place does not exist; None on a network failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {} if e.code == 404 else None
    except (urllib.error.URLError, OSError, ValueError):
        return None


def _down() -> PlaceServiceDown:
    return PlaceServiceDown("could not reach the ZIP code service (api.zippopotam.us); check the network")


def lookup_zip(zip_code: str, cache_path: Path | None = None) -> Place | None:
    """US ZIP to a Place, or None when there is no such ZIP. Raises PlaceServiceDown when offline."""
    zip_code = "".join(c for c in zip_code if c.isdigit())[:5]
    if len(zip_code) != 5:
        return None
    path = cache_path or CACHE
    cache = _load_cache(path)
    if zip_code in cache:
        hit = cache[zip_code]
        return Place(zip_code, hit["city"], hit["state"], hit["lat"], hit["lon"]) if hit else None

    body = _fetch(ZIP_API + zip_code)
    if body is None:
        raise _down()  # not cached: next time may work
    try:
        first = (body.get("places") or [])[0]
        place = Place(zip_code, first["place name"], first["state abbreviation"],
                      float(first["latitude"]), float(first["longitude"]))
    except (KeyError, IndexError, ValueError, TypeError, AttributeError):
        cache[zip_code] = None
        _save_cache(path, cache)
        return None

    cache[zip_code] = {"city": place.city, "state": place.state, "lat": place.lat, "lon": place.lon}
    _save_cache(path, cache)
    return place


def lookup_city(city: str, state: str, cache_path: Path | None = None) -> Place | None:
    """A US city and state to a Place at the middle of its ZIP codes, or None (PlaceServiceDown offline).

    The service matches loosely ("San Francisco" also brings "South San Francisco"), so
    only places with the exact name count when there are any. Many PO-box ZIP codes share
    one placeholder point, so each point counts once before taking the median.
    """
    city, code = " ".join((city or "").split()), state_code(state)
    if not city or not code:
        return None
    key = f"city:{code}:{city.lower()}"
    path = cache_path or CACHE
    cache = _load_cache(path)
    if key in cache:
        hit = cache[key]
        return Place("", hit["city"], hit["state"], hit["lat"], hit["lon"]) if hit else None

    body = _fetch(f"{ZIP_API}{code.lower()}/{urllib.parse.quote(city.lower())}")
    if body is None:
        raise _down()
    try:
        places = body.get("places") or []
        exact = [p for p in places if p["place name"].lower() == city.lower()] or places
        points = sorted({(round(float(p["latitude"]), 3), round(float(p["longitude"]), 3)) for p in exact})
        place = Place("", exact[0]["place name"], code, statistics.median(p[0] for p in points),
                      statistics.median(p[1] for p in points))
    except (KeyError, IndexError, ValueError, TypeError, AttributeError, statistics.StatisticsError):
        cache[key] = None
        _save_cache(path, cache)
        return None
    cache[key] = {"city": place.city, "state": place.state, "lat": place.lat, "lon": place.lon}
    _save_cache(path, cache)
    return place


_ZIP_IN_TEXT = re.compile(r"\b(\d{5})(?:-\d{4})?\b")


def parse_location(text: str) -> tuple[str, str, str]:
    """What the coordinator typed in the place box, as (zip, city, state).

    "11215", "Brooklyn, NY", "Brooklyn NY 11215" and "Austin, Texas" all work; a ZIP
    code wins when there is one, because it is the more precise.
    """
    text = " ".join((text or "").split())
    m = _ZIP_IN_TEXT.search(text)
    if m:
        return m.group(1), "", ""
    if "," in text:
        city, _, rest = text.partition(",")
        return "", city.strip(), state_code(rest)
    words = text.split()
    for n in (2, 1):  # "Brooklyn NY", "Salt Lake City Utah", "New York New York"
        if len(words) > n and state_code(" ".join(words[-n:])):
            return "", " ".join(words[:-n]), state_code(" ".join(words[-n:]))
    return "", text, ""


def find_place(text: str, cache_path: Path | None = None) -> Place | None:
    zip_code, city, state = parse_location(text)
    if zip_code:
        return lookup_zip(zip_code, cache_path)
    return lookup_city(city, state, cache_path)


def miles_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_MILES * math.asin(math.sqrt(a))
