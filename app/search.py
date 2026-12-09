"""Find trials that are recruiting today, near the patient.

This is the step the rest of the project did not have. Workstreams 1 and 2 work
from TrialGPT's April 2021 snapshot; a coordinator needs trials open now, close
enough for their patient to travel to.

Two filters, both in code, never a model:
- ClinicalTrials.gov narrows by condition, recruiting status and a radius;
- we then measure the distance to every listed site ourselves and keep the
  nearest one, so the radius the app shows is one we computed, not one we were
  told. Any trial whose nearest site is outside the radius is dropped here.

The nearest site is reported with each trial so the worksheet can say where the
patient would actually go.

The search reads every page ClinicalTrials.gov has, 200 trials a page, up to
SEARCH_CAP nearby trials, so the code rules and the ranker see every nearby trial,
not only the first page. A page takes about half a second (Dec 3: 272 breast
cancer trials within 50 miles of Brooklyn came in 2 pages, 0.8 s).
"""
from __future__ import annotations

import urllib.parse
from dataclasses import dataclass

from trialsieve.ctgov import API, FIELDS, _get, parse_study
from trialsieve.trial import Trial

from .geo import miles_between

# Statuses that mean a patient could still join. "Recruiting" alone is the
# default; the other two are open but not yet taking walk-ins, so they are shown
# only when the caller asks for them.
OPEN_NOW = ("RECRUITING",)
OPEN_SOON = ("RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION")

SEARCH_FIELDS = FIELDS + ["protocolSection.contactsLocationsModule"]
PAGE_SIZE = 200
# The most nearby trials one search reads (5 pages). None of the eight example patients
# comes close (the most is 272); a broad search in a big city could.
SEARCH_CAP = 1000


class Found(list):
    """The candidates, nearest first, plus what the search saw on the way."""

    def __init__(self, items=(), total: int | None = None, pages: int = 0, capped: bool = False):
        super().__init__(items)
        self.total = total  # trials ClinicalTrials.gov matched, by its own count (before our distance check)
        self.pages = pages  # pages fetched
        self.capped = capped  # True when nearby trials were left unread because of the cap


@dataclass
class Candidate:
    """A trial plus the nearest place the patient could join it."""

    trial: Trial
    site: str
    city: str
    state: str
    miles: float

    def where(self) -> str:
        place = ", ".join(p for p in (self.city, self.state) if p)
        return f"{self.site} ({place}) - {self.miles:.0f} miles" if place else self.site


def _nearest_site(study: dict, lat: float, lon: float) -> tuple[str, str, str, float] | None:
    """Closest site with coordinates, as (facility, city, state, miles)."""
    best = None
    locations = study.get("protocolSection", {}).get("contactsLocationsModule", {}).get("locations") or []
    for loc in locations:
        point = loc.get("geoPoint") or {}
        if "lat" not in point or "lon" not in point:
            continue
        miles = miles_between(lat, lon, point["lat"], point["lon"])
        if best is None or miles < best[3]:
            best = (loc.get("facility", "Unnamed site"), loc.get("city", ""), loc.get("state", ""), miles)
    return best


def search_near(condition: str, lat: float, lon: float, radius_miles: float = 50.0,
                limit: int = SEARCH_CAP, statuses: tuple[str, ...] = OPEN_NOW,
                on_page=None) -> Found:
    """Trials matching `condition`, recruiting, with a site inside the radius.

    Sorted by distance. Pages through the answer until it ends or `limit` nearby trials
    are in hand; the first page asks ClinicalTrials.gov for its total, so the page can
    say when the cap left trials unread. The ranker's top_k then decides which ones
    cost a model call. (Dec 2: with 60, a Brooklyn breast-cancer search inside 50 miles
    kept only trials within 3 miles, so the ranker never saw one further out; with one
    page of 200 it missed 72 of the 272 nearby.) `on_page(n)`, when given, hears the number
    of each page before it is fetched, so the app can show how far the search is.
    """
    found: list[Candidate] = []
    token, total, pages, unread = None, None, 0, False
    while True:
        if on_page is not None:
            on_page(pages + 1)
        query = {
            "query.cond": condition,
            "filter.overallStatus": "|".join(statuses),
            "filter.geo": f"distance({lat},{lon},{radius_miles}mi)",
            "fields": ",".join(SEARCH_FIELDS),
            "pageSize": str(PAGE_SIZE),
        }
        if token:
            query["pageToken"] = token
        else:
            query["countTotal"] = "true"
        payload = _get(API + "?" + urllib.parse.urlencode(query))
        pages += 1
        if total is None and isinstance(payload.get("totalCount"), int):
            total = payload["totalCount"]
        for study in payload.get("studies", []):
            near = _nearest_site(study, lat, lon)
            if near is None or near[3] > radius_miles:
                continue  # the distance filter, measured in code
            found.append(Candidate(parse_study(study), *near))
        token = payload.get("nextPageToken")
        if not token:
            break
        if len(found) >= limit:
            unread = True  # more pages left: the cap stops the search here
            break

    found.sort(key=lambda c: c.miles)
    return Found(found[:limit], total=total, pages=pages, capped=unread or len(found) > limit)
