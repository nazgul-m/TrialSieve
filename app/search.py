"""Find trials that are recruiting today, near the patient.

This is the step the rest of the project did not have. Workstreams 1 and 2 work
from TrialGPT's April 2021 snapshot; a coordinator needs trials open now, close
enough for their patient to travel to.

Three filters, all in code, never a model:
- ClinicalTrials.gov narrows by condition, recruiting status and a radius;
- we then measure the distance to every listed site ourselves, so the radius the
  app shows is one we computed, not one we were told. Any trial with no site
  inside the radius is dropped here;
- each site has its own status. The site we keep is the nearest one inside the
  radius that is itself recruiting. A trial whose sites inside the radius list
  statuses but none is recruiting is dropped too, and counted, so the page can say
  how many (Dec 8: three trials the app called likely eligible had no open site
  within 50 miles). A trial that lists no site status at all keeps its nearest site,
  marked "site status not listed".

The chosen site travels with each trial, with its contacts (the site's own, or the
study's central contact when the site lists no phone or email), so the page and the
worksheet can say where the patient would go and whom to call.

The search reads every page ClinicalTrials.gov has, 200 trials a page, up to
SEARCH_CAP nearby trials, so the code rules and the ranker see every nearby trial,
not only the first page. A page takes about half a second (Dec 3: 272 breast
cancer trials within 50 miles of Brooklyn came in 2 pages, 0.8 s).
"""
from __future__ import annotations

import urllib.parse
from dataclasses import dataclass, field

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

    def __init__(self, items=(), total: int | None = None, pages: int = 0, capped: bool = False,
                 no_open_site: list | None = None):
        super().__init__(items)
        self.total = total  # trials ClinicalTrials.gov matched, by its own count (before our distance check)
        self.pages = pages  # pages fetched
        self.capped = capped  # True when nearby trials were left unread because of the cap
        self.no_open_site = list(no_open_site or [])  # NCT IDs: sites inside the radius, none recruiting


@dataclass
class Candidate:
    """A trial plus the nearest place the patient could join it, and whom to contact there."""

    trial: Trial
    site: str
    city: str
    state: str
    miles: float
    zip_code: str = ""
    status: str = ""  # the site's own status ("RECRUITING"); "" when the trial lists no site status
    contacts: list = field(default_factory=list)  # [{name, role, phone, phone_ext, email, central}]

    def where(self) -> str:
        place = ", ".join(p for p in (self.city, self.state) if p)
        return f"{self.site} ({place}) - {self.miles:.0f} miles" if place else self.site

    def details(self) -> dict:
        """The chosen site as the Result keeps it (JSON): where it is, how far, its status, contacts."""
        return {"facility": self.site, "city": self.city, "state": self.state, "zip": self.zip_code,
                "miles": round(self.miles, 1), "status": self.status, "contacts": list(self.contacts)}


def _contact(c: dict, central: bool = False) -> dict:
    return {"name": str(c.get("name") or "").strip(), "role": str(c.get("role") or "").strip(),
            "phone": str(c.get("phone") or "").strip(), "phone_ext": str(c.get("phoneExt") or "").strip(),
            "email": str(c.get("email") or "").strip(), "central": central}


def site_contacts(location: dict, module: dict, most: int = 3) -> list[dict]:
    """Whom to contact at a site: its own contacts, reachable ones (a phone or an email) first;
    when none of them has a phone or an email, the study's central contacts after them, marked."""
    own = [_contact(c) for c in location.get("contacts") or [] if c.get("name") or c.get("phone") or c.get("email")]
    own.sort(key=lambda c: (not (c["phone"] or c["email"]), c["role"] != "CONTACT"))
    if any(c["phone"] or c["email"] for c in own):
        return own[:most]
    central = [_contact(c, central=True) for c in module.get("centralContacts") or []
               if c.get("phone") or c.get("email")]
    return own[:most] + central[:2]


def choose_site(study: dict, lat: float, lon: float, radius_miles: float,
                statuses: tuple[str, ...] = ("RECRUITING",)) -> tuple[Candidate | None, str]:
    """The site the patient would go to, and why there is none.

    (candidate, "") for the nearest site inside the radius whose own status is one of
    `statuses`; when no site inside the radius has a status, the nearest of those (status "").
    (None, "far"): no site inside the radius. (None, "closed"): sites inside the radius,
    none of them open.
    """
    module = study.get("protocolSection", {}).get("contactsLocationsModule", {}) or {}
    inside = []
    for loc in module.get("locations") or []:
        point = loc.get("geoPoint") or {}
        if "lat" not in point or "lon" not in point:
            continue
        miles = miles_between(lat, lon, point["lat"], point["lon"])
        if miles <= radius_miles:
            inside.append((miles, loc))
    if not inside:
        return None, "far"
    inside.sort(key=lambda x: x[0])
    open_now = [x for x in inside if str(x[1].get("status") or "").upper() in statuses]
    unlisted = [x for x in inside if not x[1].get("status")]
    chosen = (open_now or unlisted or [None])[0]
    if chosen is None:
        return None, "closed"
    miles, loc = chosen
    return Candidate(parse_study(study), loc.get("facility", "Unnamed site"), loc.get("city", ""),
                     loc.get("state", ""), miles, zip_code=str(loc.get("zip") or ""),
                     status=str(loc.get("status") or "").upper(), contacts=site_contacts(loc, module)), ""


def search_near(condition: str, lat: float, lon: float, radius_miles: float = 50.0,
                limit: int = SEARCH_CAP, statuses: tuple[str, ...] = OPEN_NOW,
                on_page=None) -> Found:
    """Trials matching `condition`, recruiting, with a recruiting site inside the radius.

    Sorted by distance to that site; `no_open_site` lists the trials dropped because their
    sites inside the radius are not recruiting (a site's status counts when it is one of
    `statuses`). Pages through the answer until it ends or `limit` nearby trials
    are in hand; the first page asks ClinicalTrials.gov for its total, so the page can
    say when the cap left trials unread. The ranker's top_k then decides which ones
    cost a model call. (Dec 2: with 60, a Brooklyn breast-cancer search inside 50 miles
    kept only trials within 3 miles, so the ranker never saw one further out; with one
    page of 200 it missed 72 of the 272 nearby.) `on_page(n)`, when given, hears the number
    of each page before it is fetched, so the app can show how far the search is.
    """
    found: list[Candidate] = []
    closed: list[str] = []  # trials with sites inside the radius, none of them recruiting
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
            chosen, why = choose_site(study, lat, lon, radius_miles, statuses)
            if why == "far":
                continue  # the distance filter, measured in code
            if why == "closed":
                closed.append(study.get("protocolSection", {}).get("identificationModule", {}).get("nctId", ""))
                continue  # no site inside the radius is recruiting
            found.append(chosen)
        token = payload.get("nextPageToken")
        if not token:
            break
        if len(found) >= limit:
            unread = True  # more pages left: the cap stops the search here
            break

    found.sort(key=lambda c: c.miles)
    return Found(found[:limit], total=total, pages=pages, capped=unread or len(found) > limit,
                 no_open_site=closed)
