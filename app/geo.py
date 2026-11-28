"""Turn a patient's ZIP code into coordinates, and measure distance to a site.

Workstream 3 owns the distance filter. The rule is the same as for age and sex:
distance decides whether a patient can take part, so it is arithmetic in code,
never a model's opinion.

ZIP lookup uses the free Zippopotam.us service (no key, no account) and caches
every answer to a JSON file, so a demo runs offline once the ZIPs it needs have
been seen. If the lookup fails the caller gets None and the app asks for a city
instead of guessing.
"""
from __future__ import annotations

import json
import math
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ZIP_API = "https://api.zippopotam.us/us/"
USER_AGENT = "trialsieve-class-project/0.1"
CACHE = Path("data/zip_cache.json")
EARTH_MILES = 3958.7613


@dataclass(frozen=True)
class Place:
    zip_code: str
    city: str
    state: str
    lat: float
    lon: float

    def label(self) -> str:
        return f"{self.city}, {self.state} {self.zip_code}"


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


def lookup_zip(zip_code: str, cache_path: Path | None = None) -> Place | None:
    """US ZIP to a Place, or None when it cannot be resolved."""
    zip_code = "".join(c for c in zip_code if c.isdigit())[:5]
    if len(zip_code) != 5:
        return None
    path = cache_path or CACHE
    cache = _load_cache(path)
    if zip_code in cache:
        hit = cache[zip_code]
        return Place(zip_code, hit["city"], hit["state"], hit["lat"], hit["lon"]) if hit else None

    req = urllib.request.Request(ZIP_API + zip_code, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = json.load(r)
        first = (body.get("places") or [])[0]
        place = Place(zip_code, first["place name"], first["state abbreviation"],
                      float(first["latitude"]), float(first["longitude"]))
    except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError, json.JSONDecodeError):
        cache[zip_code] = None
        _save_cache(path, cache)
        return None

    cache[zip_code] = {"city": place.city, "state": place.state, "lat": place.lat, "lon": place.lon}
    _save_cache(path, cache)
    return place


def miles_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_MILES * math.asin(math.sqrt(a))
