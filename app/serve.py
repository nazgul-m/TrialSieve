"""The screen a coordinator uses: paste a note, get three groups with evidence.

Run it:

    python -m app                  # live: ClinicalTrials.gov, the ranker, Gemini when set up
    python -m app --judge mock     # the same with no model calls (every rule stays unknown)
    python -m app --replay         # every recorded example patient: no network, no key
    python -m app --panel          # screen every example patient live, print a table, record each
    python -m app --panel --outside  # the same with the five notes written outside the team

The page offers eight made-up example patients (app/examples.json) and five notes written
outside the team (app/outside_notes.json, published case reports) in a picker; choosing one
fills the note and reads the condition, place, age and sex from it, as pasting a note does.

The results start with the next step: for each likely-eligible trial, the nearest site that
is still recruiting, its contact and a "Contact this site" button; for each trial that needs
information, the first rules to check in the chart. The worksheet follows, then the three
groups with their evidence.

Python's own http.server, no web framework, so a clean checkout runs on any machine with
Python 3.10 or newer. The whole project keeps this property: `trialsieve` has no
dependencies either.

Every verdict on this page carries the sentence from the note it was based on, and
"unknown" is shown as its own state rather than hidden, because a rule we cannot check is
the thing a coordinator most needs to see. Every model call goes to the call log
(`logs/model_calls.jsonl`), and each screen shows its time, model calls and cost.

A screen runs in the background (`jobs.py`): Screen this patient sends the browser to the
screen's own page, /screen/<trace>, which shows what it is doing ("7 of 15 trials
checked") and the seconds so far, then the results. A second click joins the first screen.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from trialsieve import calllog, gemini
from trialsieve.gemini import REPO_ROOT, ModelError, configured, make_judge
from trialsieve.patient import age_text, read_patient, sex_text
from trialsieve.schema import Group
from trialsieve.worksheet import CHECK_FIRST, contact_name, contact_text

from . import extract as reading
from . import replay as replaying
from .examples import by_id
from .examples import load as load_examples
from .examples import load_outside
from .jobs import Jobs, screen_key
from .pipeline import screen

HOST, PORT = "127.0.0.1", 8000
APP_LOG = REPO_ROOT / "logs" / "model_calls.jsonl"  # TRIALSIEVE_CALL_LOG overrides it

# Trials judged per screen unless the form says otherwise ("Max trials to screen"); the
# panel uses it too. Why this number: results/2026-12-03/demo-panel/README.md.
DEFAULT_TOP_K = 15
MAX_TOP_K = 40

EXAMPLES = load_examples()  # the made-up patients the picker offers (app/examples.json)
OUTSIDE = load_outside()  # notes written outside the team, from published case reports (app/outside_notes.json)
OUTSIDE_IDS = {e.id for e in OUTSIDE}
PLACEHOLDER = ("Paste a de-identified referral or consult summary: age and sex, diagnosis, treatment so far, "
               "recent labs and tests, and the city, state and ZIP code where the patient lives.")

GROUP_TITLE = {
    Group.LIKELY_ELIGIBLE: "Likely eligible",
    Group.NEEDS_INFO: "Needs information",
    Group.EXCLUDED: "Excluded",
}
GROUP_BLURB = {
    Group.LIKELY_ELIGIBLE: "Nothing rules the patient out and every inclusion rule is met.",
    Group.NEEDS_INFO: "Nothing rules the patient out, but the note does not answer every rule.",
    Group.EXCLUDED: "A rule rules the patient out, with the quote that shows it.",
}
LABEL_CLASS = {"met": "met", "not_met": "notmet", "unknown": "unknown", "not_applicable": "na"}
LABEL_TEXT = {"met": "met", "not_met": "not met", "unknown": "unknown", "not_applicable": "n/a"}
TRACE_RE = re.compile(r"^[0-9a-f]{16}$")

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#faf9f7;color:#23221f;font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:32px 20px 80px}
h1{font-size:22px;font-weight:600;margin:0 0 4px}
h1 span{color:#8a8880;font-weight:400}
.sub{color:#6b6963;margin:0 0 24px;font-size:14px}
form{background:#fff;border:1px solid #e3e1db;border-radius:10px;padding:20px;margin-bottom:24px}
label{display:block;font-size:13px;font-weight:600;margin:14px 0 5px}
label:first-child{margin-top:0}
textarea,input,select{width:100%;padding:9px 11px;border:1px solid #d6d4cd;border-radius:6px;
  font:inherit;background:#fff;color:inherit}
textarea{min-height:120px;resize:vertical}
#pick{display:none}
.pick{margin-bottom:16px;padding-bottom:16px;border-bottom:1px solid #efeee9}
.pickrow{display:flex;gap:8px;align-items:center}.pickrow select{flex:1;min-width:0}
.pickrow button{margin-top:0}
.row{display:flex;flex-wrap:wrap;gap:12px}.row>div{flex:1;min-width:150px}
button{margin-top:18px;padding:10px 20px;background:#23221f;color:#fff;border:0;border-radius:6px;
  font:inherit;font-weight:600;cursor:pointer}
button:hover{background:#3d3b36}
button.ghost{margin-top:8px;padding:6px 14px;background:#fff;color:#23221f;border:1px solid #d6d4cd;font-weight:500}
button.ghost:hover{background:#f3f1ea}
.readrow{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin-bottom:4px}
.hint{font-size:12px;color:#8a8880;font-weight:400}
.bar{display:flex;flex-wrap:wrap;gap:20px;background:#fff;border:1px solid #e3e1db;border-radius:10px;
  padding:14px 18px;margin-bottom:8px;font-size:13px}
.bar b{display:block;font-size:17px;font-weight:600}
.bar span{color:#6b6963}
.warn{background:#fdf6e3;border:1px solid #e8d9a8;border-radius:8px;padding:12px 16px;
  margin:16px 0 24px;font-size:13px;color:#6b5a1f}
.err{background:#fdeeec;border:1px solid #f0c8c2;border-radius:8px;padding:12px 16px;
  margin-bottom:20px;font-size:14px;color:#8c2f22}
.ok{background:#eef4ef;border:1px solid #cfe0d3;border-radius:8px;padding:12px 16px;
  margin-bottom:20px;font-size:14px;color:#2e5c3b}
.replay{background:#24406b;color:#fff;border-radius:8px;padding:12px 16px;margin-bottom:20px;font-size:14px}
.replay b{letter-spacing:.06em}
section{margin-top:32px}
.gh{display:flex;align-items:baseline;gap:10px}
.gh h2{font-size:17px;font-weight:600;margin:0}
.gh em{color:#8a8880;font-size:13px;font-style:normal}
.gb{color:#6b6963;font-size:13px;margin:2px 0 12px}
.card{background:#fff;border:1px solid #e3e1db;border-left:3px solid #c9c7bf;border-radius:8px;
  padding:16px 18px;margin-bottom:12px}
.card.eligible{border-left-color:#4a8a5c}.card.info{border-left-color:#c79a2e}
.card.excluded{border-left-color:#a8564a}
.card h3{font-size:15px;font-weight:600;margin:0 0 4px}
.card h3 a{color:inherit;text-decoration:none;border-bottom:1px solid #d6d4cd}
.where{color:#6b6963;font-size:13px;margin:0 0 12px}
table{width:100%;border-collapse:collapse;font-size:13px}
td{padding:6px 8px;border-top:1px solid #efeee9;vertical-align:top}
td:first-child{width:76px;padding-left:0}td:last-child{padding-right:0}
.chip{display:inline-block;padding:1px 8px;border-radius:10px;font-size:11px;font-weight:600}
.met{background:#e4efe6;color:#2e5c3b}.notmet{background:#f7e3e0;color:#8c2f22}
.unknown{background:#f3f1ea;color:#6b6963}.na{background:#f3f1ea;color:#9b9992}
.q{color:#4a4842;font-style:italic}
.q:before{content:"\\201C"}.q:after{content:"\\201D"}
.src{color:#9b9992;font-size:11px}
details{margin-top:10px;font-size:13px}
summary{cursor:pointer;color:#6b6963}
.ws{background:#f6f5f1;border:1px solid #e3e1db;border-radius:6px;padding:14px;
  white-space:pre-wrap;font:12px/1.5 ui-monospace,Menlo,monospace;margin-top:10px;max-height:380px;overflow:auto}
.dl{display:inline-block;margin-top:10px;font-size:13px}
.empty{color:#8a8880;font-size:13px;background:#fff;border:1px dashed #ddd9d0;border-radius:8px;padding:14px 18px}
.row>div.grow{flex:2 1 260px;display:flex;align-items:flex-end}
.row>div.grow .hint{margin:0 0 9px}
.next{background:#fff;border:1px solid #cfe0d3;border-left:4px solid #4a8a5c;border-radius:10px;
  padding:16px 18px;margin:16px 0 8px}
.next .gb{margin-bottom:4px}
.used{font-size:13px;color:#4a4842;background:#f6f5f1;border-radius:6px;padding:8px 10px;margin:8px 0 12px}
.act{border-top:1px solid #efeee9;padding:12px 0 10px}
.act h3{font-size:15px;font-weight:600;margin:0 0 2px}
.act h3 a{color:inherit;text-decoration:none;border-bottom:1px solid #d6d4cd}
.act p{margin:2px 0;font-size:13px}
.sub2{font-size:14px;font-weight:600;margin:18px 0 0}
.who{color:#4a4842}.who a{color:#24406b}
.cta{display:inline-block;margin:8px 10px 2px 0;padding:8px 16px;background:#2e5c3b;color:#fff;border-radius:6px;
  font-weight:600;font-size:14px;text-decoration:none}
.cta:hover{background:#244a2f}
ol.check{margin:4px 0 2px;padding-left:22px;font-size:13px}
.sheet .ws{max-height:460px}
td,li,h3,.where,.who,.used,.warn,.ws,.act p{overflow-wrap:anywhere}
.row+.row{margin-top:12px}
"""

# Reads the note as soon as it is pasted, and fills the fields the coordinator has not typed
# in: condition, place, age and sex. Without JavaScript, the "Read the note" button does the
# same on the server. age_read and sex_read keep what was read, so the server can tell what
# the coordinator changed.
JS = """
(function () {
  var f = document.querySelector('form.screen');
  if (!f || !window.fetch || !window.URLSearchParams) return;
  var note = f.elements.note, cond = f.elements.condition, loc = f.elements.location;
  var age = f.elements.age, sex = f.elements.sex;
  var hint = document.getElementById('readhint'), phint = document.getElementById('patienthint');
  [cond, loc, age, sex].forEach(function (el) {
    if (!el) return;
    ['input', 'change'].forEach(function (ev) { el.addEventListener(ev, function () { el.dataset.typed = '1'; }); });
  });
  var last = note.value.trim();
  function read() {
    var text = note.value.trim();
    if (!text || text === last) return;
    last = text;
    hint.textContent = 'Reading the note...';
    var body = new URLSearchParams({note: text, trace: f.elements.trace.value});
    fetch('/api/extract', {method: 'POST', body: body})
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d.condition && !(cond.dataset.typed && cond.value)) cond.value = d.condition;
        if (d.location && !(loc.dataset.typed && loc.value)) loc.value = d.location;
        hint.textContent = d.hint || '';
        if (age) { if (!age.dataset.typed) age.value = d.age || ''; f.elements.age_read.value = d.age || ''; }
        if (sex) { if (!sex.dataset.typed) sex.value = d.sex || ''; f.elements.sex_read.value = d.sex || ''; }
        if (phint) phint.textContent = d.patient_hint || '';
      })
      .catch(function () { hint.textContent = ''; });
  }
  note.addEventListener('paste', function () { setTimeout(read, 0); });
  note.addEventListener('change', read);
  // The example picker: choosing a patient fills the note and reads it, with no reload.
  var pick = document.getElementById('example'), use = document.getElementById('use');
  if (pick) {
    if (use) use.hidden = true;
    pick.addEventListener('change', function () {
      var o = pick.options[pick.selectedIndex];
      if (!o || !o.value) return;
      note.value = o.getAttribute('data-note');
      [cond, loc, age, sex].forEach(function (el) { if (el) { el.value = ''; delete el.dataset.typed; } });
      if (o.getAttribute('data-place')) { loc.value = o.getAttribute('data-place'); loc.dataset.typed = '1'; }
      last = '';
      read();
    });
  }
})();
"""

JOB_CSS = """
.job{background:#fff;border:1px solid #e3e1db;border-radius:10px;padding:16px 18px;margin-bottom:24px}
.jobrow{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.jobrow b{font-size:16px;font-weight:600}
.jobrow span{color:#6b6963;font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap}
.meter{height:6px;background:#efeee9;border-radius:3px;overflow:hidden;margin:12px 0 10px}
.meter i{display:block;height:100%;background:#4a8a5c;transition:width .4s}
.jobnote{color:#6b6963;font-size:13px;margin:6px 0 0}
.jobnote:empty{display:none}
.job .warn{margin:12px 0 0}
button:disabled,button:disabled:hover{background:#8a8880;cursor:default}
"""

# One screen per click: the first click disables Screen this patient, so a double click sends
# one form (the server joins a second one to the first screen anyway). On a screen's page, it
# asks /api/screen/<trace> how far the screen is, about every 0.7 seconds, and loads the results
# when they are ready. Without JavaScript, that page reloads itself every 2 seconds.
JOB_JS = """
(function () {
  var f = document.querySelector('form.screen');
  // Screen this patient: not "Read the note" (formaction) nor the picker's Use (form=pick)
  var go = f && f.querySelector('button[type=submit]:not([formaction]):not([form])');
  var box = document.getElementById('job');
  function busy(on) {
    if (!go) return;
    go.disabled = on;
    go.textContent = on ? 'Screening...' : 'Screen this patient';
  }
  if (go) {
    var sent = false;
    f.addEventListener('submit', function (e) {
      if (e.submitter && e.submitter !== go) return;  // "Read the note" is not a screen
      if (sent) { e.preventDefault(); return; }
      sent = true;
      setTimeout(function () { busy(true); }, 0);
    });
    window.addEventListener('pageshow', function (e) {
      if (e.persisted && !box) { sent = false; busy(false); }  // back to this page: a new click may screen
    });
    if (box) busy(true);
  }
  if (location.hash === '#results') {
    var r = document.getElementById('results');
    if (r) r.scrollIntoView();
  }
  if (!box || !window.fetch) return;
  var trace = box.getAttribute('data-trace');
  var stage = document.getElementById('stage'), secs = document.getElementById('secs');
  var fill = document.getElementById('fill'), note = document.getElementById('busy');
  var tier = document.getElementById('tier');
  function show(d) {
    stage.textContent = d.stage;
    secs.textContent = Math.round(d.seconds) + ' s';
    fill.style.width = (d.total ? Math.round(100 * d.done / d.total) : 4) + '%';
    note.textContent = d.busy || '';
    if (d.free_tier && tier.hidden) { tier.textContent = d.free_tier_text; tier.hidden = false; }
  }
  function poll() {
    fetch('/api/screen/' + trace, {cache: 'no-store'})
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d.state === 'running') { show(d); setTimeout(poll, 700); return; }
        if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
        if (history.replaceState) history.replaceState(null, '', '/screen/' + trace + '#results');
        location.reload();
      })
      .catch(function () { setTimeout(poll, 2000); });
  }
  setTimeout(poll, 300);
})();
"""
REFRESH = "<noscript><meta http-equiv=refresh content=2></noscript>"  # a screen's page without JavaScript


def replay_banner(recordings: list) -> str:
    """REPLAY and when: one recording's time, or the span of several, in Eastern time."""
    if len(recordings) == 1:
        rec = recordings[0]
        who = f"{html.escape(rec.title)}, " if rec.title else ""
        return (f"<div class=replay><b>REPLAY</b> &middot; {who}a screen recorded on "
                f"{html.escape(replaying.eastern(rec.recorded_at))}. Nothing on this page uses the network "
                f"or a model: the trials, verdicts, time and cost are the recorded ones.</div>")
    times = sorted(r.recorded_at for r in recordings)
    first, last = replaying.eastern(times[0]), replaying.eastern(times[-1])
    day, _, start = first.partition(" at ")
    day2, _, end = last.partition(" at ")
    span = f"on {first}" if first == last else (
        f"on {day} between {start.removesuffix(' ET')} and {end}" if day == day2 else f"between {first} and {last}")
    return (f"<div class=replay><b>REPLAY</b> &middot; {len(recordings)} example patients, screened and "
            f"recorded {html.escape(span)}. Choose one: nothing here uses the network or a model.</div>")


def page(body: str, banner: str = "", replay: bool = False, head: str = "") -> bytes:
    title = "TrialSieve (replay)" if replay else "TrialSieve"
    return (f"<!doctype html><html lang=en><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{title}</title><style>{CSS}{JOB_CSS}</style>{head}"
            f"<body><div class=wrap>{banner}<h1>TrialSieve <span>pre-screening</span></h1>"
            f"<p class=sub>Paste a de-identified patient summary. Every verdict shows the sentence "
            f"it came from, and says <b>unknown</b> when the note is silent.</p>{body}"
            f"</div><script>{JS}</script><script>{JOB_JS}</script></body></html>").encode()


def picker(choices: list, selected: str = "") -> str:
    """The example patients, as (id, title, note): the team's made-up ones, then the notes written
    by others (published case reports), each in its own group. Works without JavaScript: Use
    reloads the page."""
    if not choices:
        return ""
    places = {e.id: e.place for e in OUTSIDE}

    def option(cid: str, title: str, note: str) -> str:
        place = f" data-place=\"{html.escape(places[cid])}\"" if places.get(cid) else ""
        return (f"<option value=\"{html.escape(cid)}\" data-note=\"{html.escape(note)}\"{place}"
                f"{' selected' if cid == selected else ''}>{html.escape(title)}</option>")

    ours = [c for c in choices if c[0] not in OUTSIDE_IDS]
    theirs = [c for c in choices if c[0] in OUTSIDE_IDS]
    if theirs:
        label, about = "Example patients", (
            "<p class=hint>Two groups: made up by the team, and written by others (patient summaries from "
            "published case reports, unchanged; PMC-Patients, Zhao et al. 2023, CC BY-NC-SA 4.0). Those reports "
            "give no US place, so each brings the ZIP code of an academic medical center.</p>")
        options = "".join(f"<optgroup label=\"{name}\">{''.join(option(*c) for c in group)}</optgroup>"
                          for name, group in (("Made up by the team", ours),
                                              ("Written by others (published case reports)", theirs)) if group)
    else:
        label, about = "Example patients (made up)", ""
        options = "".join(option(*c) for c in choices)
    return (f"<div class=pick><label for=example>{label}</label>"
            f"<div class=pickrow><select id=example name=example form=pick>"
            f"<option value=\"\">Choose one to fill in its note</option>{options}</select>"
            f"<button type=submit form=pick class=ghost id=use>Use</button></div>{about}</div>")


# ---- age and sex: read from the note by code, and what the coordinator changed ---------------
def patient_hint(note: str, reading) -> str:
    """The line beside Age and Sex: the words they came from, anything left out, and conflicts."""
    if not note.strip():
        return ""
    words = reading.words(note)
    if words:
        parts = [f'Read from "{words}".']
    else:
        parts = [f'Age read from "{reading.age.quote}".' if reading.age else "The note gives no age."]
        if reading.sex is not None and reading.sex.basis == "pronouns":
            parts.append(f'Sex read from the pronouns ("{" ".join(reading.sex.quote.split()[:4])} ...").')
        elif reading.sex is not None:
            parts.append(f'Sex read from "{reading.sex.quote}".')
        elif not reading.problems:
            parts.append("The note gives no sex.")
    if reading.skipped:
        parts.append("Left out as someone else's: " + ", ".join(f'"{w}"' for w in reading.skipped) + ".")
    parts += list(reading.problems)
    parts.append("The code rules use these two: change them if they are wrong.")
    return " ".join(parts)


def patient_fields(note: str) -> dict:
    """The age and sex the code rules read from the note: for the form, and for /api/extract."""
    reading = read_patient(note or "")
    return {"age": age_text(reading.age), "sex": sex_text(reading.sex),
            "patient_hint": patient_hint(note or "", reading)}


def entered_values(values: dict) -> dict:
    """The age and sex the coordinator changed from what the form was filled with (age_read,
    sex_read): pipeline.screen's `age` and `sex`. Unchanged fields are left out, so the note's
    reading applies."""
    out = {}
    for name in ("age", "sex"):
        now = " ".join(str(values.get(name) or "").split())
        was = " ".join(str(values.get(f"{name}_read") or "").split())
        if now.lower() != was.lower():
            out[name] = now
    return out


def patient_form(values: dict) -> dict:
    """What the Age and Sex fields show: what the coordinator changed stays, the rest follows the note."""
    read = patient_fields(values.get("note") or "")
    changed = entered_values(values)
    sex = changed.get("sex", read["sex"]).lower()
    sex = {"f": "female", "woman": "female", "m": "male", "man": "male"}.get(sex, sex)
    out = {"age": changed.get("age", read["age"]), "sex": sex if sex in ("female", "male") else "",
           "age_read": read["age"], "sex_read": read["sex"], "hint": read["patient_hint"]}
    if changed:
        out["hint"] = (f"{out['hint']} " if out["hint"] else "") + (
            f"You changed the {' and the '.join(changed)}: the code rules use what you entered.")
    return out


def form(values: dict, hint: str = "", choices: list | None = None) -> str:
    g = lambda k, d="": html.escape(str(values.get(k) or d))
    radius = str(values.get("radius") or "50")
    options = "".join(
        f"<option value={m}{' selected' if radius == m else ''}>{m} miles</option>"
        for m in ("10", "25", "50", "100"))
    choices = [(e.id, e.title, e.note) for e in EXAMPLES + OUTSIDE] if choices is None else choices
    note = " ".join(str(values.get("note") or "").split())
    you = patient_form(values)
    sexes = "".join(f"<option value=\"{v}\"{' selected' if you['sex'] == v else ''}>{t}</option>"
                    for v, t in (("", "Not stated"), ("female", "Female"), ("male", "Male")))
    selected = values.get("example") or next((cid for cid, _, text in choices if " ".join(text.split()) == note), "")
    return f"""<form id=pick method=get action=/></form>
<form class=screen method=post action=/>
{picker(choices, selected)}
<label for=note>Patient summary <span class=hint>de-identified; no names, no MRN</span></label>
<textarea id=note name=note rows=12 placeholder="{html.escape(PLACEHOLDER)}">{g('note')}</textarea>
<div class=readrow><button type=submit class=ghost formaction=/extract>Read the note</button>
  <span id=readhint class=hint>{html.escape(hint)}</span></div>
<div class=row>
  <div><label for=condition>Condition to search</label>
    <input id=condition name=condition value="{g('condition')}" placeholder="breast cancer"></div>
  <div><label for=location>Patient ZIP code or city</label>
    <input id=location name=location value="{g('location')}" placeholder="11215 or Brooklyn, NY"></div>
  <div><label for=radius>Within</label><select id=radius name=radius>{options}</select></div>
  <div><label for=top_k>Max trials to screen</label>
    <input id=top_k name=top_k value="{g('top_k', str(DEFAULT_TOP_K))}" inputmode=numeric></div>
</div>
<div class=row>
  <div><label for=age>Age <span class=hint>years</span></label>
    <input id=age name=age value="{html.escape(you['age'])}" placeholder="not stated" autocomplete=off></div>
  <div><label for=sex>Sex</label><select id=sex name=sex>{sexes}</select></div>
  <div class=grow><span id=patienthint class=hint>{html.escape(you['hint'])}</span></div>
</div>
<input type=hidden name=age_read value="{html.escape(you['age_read'])}">
<input type=hidden name=sex_read value="{html.escape(you['sex_read'])}">
<input type=hidden name=trace value="{g('trace')}">
<button type=submit>Screen this patient</button></form>"""


def rules_table(scr) -> str:
    by_id = {r.id: r for r in scr.rules}
    rows = []
    for v in scr.verdicts:
        rule = by_id.get(v.rule_id)
        if rule is None or v.source == "skipped":
            continue
        label = getattr(v.label, "value", str(v.label))
        quote = f"<div class=q>{html.escape(v.quote)}</div>" if v.quote else ""
        reason = html.escape(v.reason or "")
        kind = getattr(rule.kind, "value", str(rule.kind))
        rows.append(
            f"<tr><td><span class='chip {LABEL_CLASS.get(label, 'na')}'>{LABEL_TEXT.get(label, label)}</span></td>"
            f"<td>{html.escape(rule.text)}<div class=src>{kind} &middot; {html.escape(v.source or '')}</div></td>"
            f"<td>{quote}<div class=src>{reason}</div></td></tr>")
    return f"<table>{''.join(rows)}</table>" if rows else ""


# ---- whom to contact ---------------------------------------------------------------------------
def _status(site: dict) -> str:
    status = (site.get("status") or "").replace("_", " ").lower()
    return status or "site status not listed"


def tel_href(contact: dict) -> str:
    ext = re.sub(r"\D", "", contact.get("phone_ext") or "")
    return "tel:" + re.sub(r"[^\d+]", "", contact.get("phone") or "") + (f";ext={ext}" if ext else "")


def contact_html(contacts, most: int = 3) -> str:
    """Each contact as name (role), phone link, email link; the study's central contact marked."""
    items = []
    for c in (contacts or [])[:most]:
        name = html.escape(contact_name(c) or ("Study contact" if c.get("central") else "Site contact"))
        tags = [t for t in ((c.get("role") or "").replace("_", " ").lower(),
                            "the study's central contact" if c.get("central") else "") if t]
        bits = [name + (f" ({', '.join(tags)})" if tags else "")]
        if c.get("phone"):
            ext = f" ext {c['phone_ext']}" if c.get("phone_ext") else ""
            bits.append(f"<a href='{html.escape(tel_href(c))}'>{html.escape(c['phone'] + ext)}</a>")
        if c.get("email"):
            bits.append(f"<a href='mailto:{html.escape(c['email'])}'>{html.escape(c['email'])}</a>")
        items.append(", ".join(bits))
    return "; ".join(items) if items else "none listed on ClinicalTrials.gov"


def referral_email(address: str, scr, site: dict | None) -> str:
    """A mailto: link asking the site about a referral. It names the trial, the site and the rules
    still open, never the patient: no age, no sex, nothing from the note."""
    where = (site or {}).get("facility") or "your site"
    subject = f"Possible referral for {scr.nct_id} (pre-screened with TrialSieve)"
    lines = [f"I have a patient who may be eligible for {scr.title or scr.nct_id} ({scr.nct_id}) at {where}. "
             f"Could we talk about a referral?"]
    if scr.to_check:
        lines += ["", "Rules we still need to confirm:"]
        lines += [f"- {t if len(t) <= 160 else t[:157] + '...'}" for t in scr.to_check[:5]]
        if len(scr.to_check) > 5:
            lines.append(f"- and {len(scr.to_check) - 5} more")
    body = "\r\n".join(lines)
    return (f"mailto:{urllib.parse.quote(address, safe='@')}?subject={urllib.parse.quote(subject)}"
            f"&body={urllib.parse.quote(body)}")


def contact_action(scr, site: dict | None) -> tuple[str, str]:
    """The "Contact this site" link and what it does: an email to the first contact with one, else a
    call to the first with a phone, else the trial's page on ClinicalTrials.gov."""
    contacts = (site or {}).get("contacts") or []
    mail = next((c for c in contacts if c.get("email")), None)
    if mail:
        who = contact_name(mail) or mail["email"]
        return (referral_email(mail["email"], scr, site),
                f"Emails {who}{' (the study' + chr(39) + 's central contact)' if mail.get('central') else ''}; "
                f"the email has no patient details.")
    phone = next((c for c in contacts if c.get("phone")), None)
    if phone:
        return tel_href(phone), f"Calls {phone['phone']}: the site lists no email."
    return (f"https://clinicaltrials.gov/study/{scr.nct_id}",
            "The site lists no contact: this opens the trial's page on ClinicalTrials.gov.")


def site_line(site: dict | None, where: str) -> str:
    """'Facility, City, State · 4 miles · recruiting', or the old recording's "where" string."""
    if not site:
        return html.escape(where or "site unknown")
    place = ", ".join(p for p in (site.get("facility"), site.get("city"), site.get("state")) if p)
    return f"{html.escape(place)} &middot; {site.get('miles', 0):.0f} miles &middot; {html.escape(_status(site))}"


def card(scr, where: str, css_class: str, site: dict | None = None) -> str:
    link = f"https://clinicaltrials.gov/study/{scr.nct_id}"
    why = ""
    if scr.why:
        items = "".join(f"<li>{html.escape(w)}</li>" for w in scr.why)
        why = f"<p class=where><b>Ruled out by:</b></p><ul>{items}</ul>"
    checks = ""
    if scr.to_check:
        items = "".join(f"<li>{html.escape(c)}</li>" for c in scr.to_check[:12])
        more = f"<li class=src>and {len(scr.to_check) - 12} more</li>" if len(scr.to_check) > 12 else ""
        n = len(scr.to_check)
        checks = (f"<details><summary>{n} rule{'' if n == 1 else 's'} to check in the chart</summary>"
                  f"<ul>{items}{more}</ul></details>")
    contact = (f"<p class='where who'>Contact: {contact_html(site.get('contacts'), most=2)}</p>"
               if site and css_class != "excluded" else "")
    return (f"<div class='card {css_class}'>"
            f"<h3><a href='{link}' target=_blank rel=noopener>{html.escape(scr.title or scr.nct_id)}</a></h3>"
            f"<p class=where>{html.escape(scr.nct_id)} &middot; {site_line(site, where)}</p>{contact}"
            f"{why}{checks}"
            f"<details><summary>Every rule and its evidence</summary>{rules_table(scr)}</details></div>")


# ---- the next step: the worksheet's action part, at the top of the results ---------------------
def _act(scr, site: dict | None, where: str) -> str:
    """One likely-eligible trial: where, whom, the Contact this site button, and what to confirm."""
    link = f"https://clinicaltrials.gov/study/{scr.nct_id}"
    href, how = contact_action(scr, site)
    nearest = "Nearest recruiting site" if (site or {}).get("status") == "RECRUITING" else "Nearest site"
    who = f"<p class=who>Contact: {contact_html(site.get('contacts'))}</p>" if site else ""
    confirm = ""
    if scr.to_check:
        more = f" and {len(scr.to_check) - CHECK_FIRST} more" if len(scr.to_check) > CHECK_FIRST else ""
        confirm = ("<p class=src>Still to confirm: " + "; ".join(html.escape(t) for t in scr.to_check[:CHECK_FIRST])
                   + more + ".</p>")
    return (f"<div class=act><h3><a href='{link}' target=_blank rel=noopener>{html.escape(scr.title or scr.nct_id)}"
            f"</a></h3><p class=where>{html.escape(scr.nct_id)} &middot; {nearest}: {site_line(site, where)}</p>{who}"
            f"<a class=cta href='{html.escape(href)}' target=_blank rel=noopener>Contact this site</a>"
            f"<span class=hint>{html.escape(how)}</span>{confirm}</div>")


def _check_first(scr, site: dict | None, where: str) -> str:
    """One needs-information trial: the first rules to check in the chart, then whom to contact."""
    link = f"https://clinicaltrials.gov/study/{scr.nct_id}"
    rules = "".join(f"<li>{html.escape(t)}</li>" for t in scr.to_check[:CHECK_FIRST])
    more = (f"<p class=src>and {len(scr.to_check) - CHECK_FIRST} more, under Needs information below</p>"
            if len(scr.to_check) > CHECK_FIRST else "")
    who = f"<p class=who>Then contact: {contact_html(site.get('contacts'), most=2)}</p>" if site else ""
    return (f"<div class=act><h3><a href='{link}' target=_blank rel=noopener>{html.escape(scr.title or scr.nct_id)}"
            f"</a></h3><p class=where>{html.escape(scr.nct_id)} &middot; {site_line(site, where)}</p>"
            f"<ol class=check>{rules}</ol>{more}{who}</div>")


def next_step(result, most_info: int = 5) -> str:
    """The Next step panel: what to do with each trial worth acting on, and the age and sex used."""
    likely = [s for s in result.screens if s.group == Group.LIKELY_ELIGIBLE]
    info = [s for s in result.screens if s.group == Group.NEEDS_INFO]
    used = result.patient_line()
    parts = [f"<section class=next><div class=gh><h2>Next step</h2>"
             f"<em>{len(likely)} to contact, {len(info)} to check</em></div>"]
    if used:
        parts.append(f"<p class=used><b>Age and sex used by the code rules:</b> {html.escape(used)} "
                     f"If that is wrong, change Age or Sex above and screen again.</p>")
    site = lambda s: result.site_details.get(s.nct_id)  # noqa: E731
    if likely:
        parts.append("<p class=gb>Likely eligible: contact the nearest site that is still recruiting about a "
                     "referral, after checking the chart.</p>")
        parts += [_act(s, site(s), result.sites.get(s.nct_id, "")) for s in likely]
    else:
        parts.append("<p class=gb>No trial is likely eligible yet. Start with the trials that need information: "
                     "check these rules in the chart, then contact the site.</p>")
    if info:
        parts.append("<h3 class=sub2>Needs information: check these in the chart first</h3>")
        parts += [_check_first(s, site(s), result.sites.get(s.nct_id, "")) for s in info[:most_info]]
        if len(info) > most_info:
            parts.append(f"<p class=src>{len(info) - most_info} more under Needs information below.</p>")
    if not likely and not info:
        parts.append("<p class=src>Every trial screened rules the patient out: see Excluded below.</p>")
    parts.append("</section>")
    return "".join(parts)


def worksheet_section(result) -> str:
    """The worksheet, near the top: a download link and the text, folded."""
    sheet = result.worksheet()
    href = "data:text/markdown;base64," + base64.b64encode(sheet.encode()).decode()
    name = re.sub(r"[^A-Za-z0-9]+", "-", result.place.zip_code or result.place.city).strip("-") or "patient"
    return (f"<section class=sheet><div class=gh><h2>Screening worksheet</h2></div>"
            f"<p class=gb>The next step and every trial's evidence on one page, to take to the chart. "
            f"<a class=dl href='{href}' download='worksheet-{name}.md'>Download worksheet</a></p>"
            f"<details><summary>Show the worksheet</summary><div class=ws>{html.escape(sheet)}</div></details>"
            f"</section>")


def results(result, replayed: bool = False) -> str:
    counts = result.counts()
    recorded = "recorded " if replayed else ""
    cached = f", {result.cache_hits} from cache" if result.cache_hits else ""
    bar = (f"<div class=bar>"
           f"<div><b>{result.searched}</b><span>found within {result.radius_miles:.0f} miles</span></div>"
           f"<div><b>{len(result.screens)}</b><span>screened</span></div>"
           f"<div><b>{counts['likely_eligible']}</b><span>likely eligible</span></div>"
           f"<div><b>{counts['needs_info']}</b><span>needs information</span></div>"
           f"<div><b>{counts['excluded']}</b><span>excluded</span></div>"
           f"<div><b>{result.seconds:.1f} s</b><span>{recorded}time</span></div>"
           f"<div><b>{result.model_calls}</b><span>{recorded}model calls{cached}</span></div>"
           f"<div><b>${result.cost_usd:.3f}</b><span>{recorded}model cost"
           + (f" (${result.list_cost_usd:.3f} without the cache)" if result.cache_hits else "")
           + "</span></div></div>")

    notes = [f"Searched <b>{html.escape(result.condition)}</b> near <b>{html.escape(result.place.label())}</b>. "
             f"Ranking: <b>{html.escape(result.ranker_name)}</b>. Judge: <b>{html.escape(result.judge_name)}</b>."]
    if result.search_capped and result.search_total:
        notes.append(f"The search read the first <b>{result.searched}</b> of the {result.search_total} trials "
                     f"ClinicalTrials.gov matched.")
    if result.no_open_site:
        n = len(result.no_open_site)
        ids = ", ".join(html.escape(x) for x in result.no_open_site[:20]) + (" ..." if n > 20 else "")
        notes.append(f"<b>{n}</b> {'trial was' if n == 1 else 'trials were'} dropped: no site within "
                     f"{result.radius_miles:.0f} miles is recruiting ({ids}).")
    if result.ruled_out_by_code:
        notes.append(f"<b>{result.ruled_out_by_code}</b> of the {result.searched} trials found were ruled out "
                     f"by the patient's age or sex, or the trial's status, before ranking.")
    if result.judge_name == "mock":
        notes.append("The mock judge answers <b>unknown</b> to every rule, so nothing can reach "
                     "<b>likely eligible</b> yet. Code rules for age, sex and recruiting status are real.")
    if result.ranker_name == "nearest-first":
        why = f" ({html.escape(result.ranker_note)})" if result.ranker_note else ""
        notes.append(f"Trials are ordered by distance, not by fit{why}.")
    if result.model_errors:
        notes.append(f"<b>{result.model_errors}</b> model calls failed (network or quota), so those trials "
                     f"show every rule as unknown. Try again in a minute.")
    cut = sum(1 for c in result.calls if c.get("outcome") == "incomplete")
    if cut:
        notes.append(f"<b>{cut}</b> {'answer was' if cut == 1 else 'answers were'} cut off at the model's output "
                     f"limit (a trial with very many rules), so {'that trial shows' if cut == 1 else 'those trials show'} "
                     f"its rules as unknown.")
    if result.quote_failures:
        notes.append(f"<b>{len(result.quote_failures)}</b> quotes could not be found in the note and "
                     f"were downgraded to unknown.")
    banner = f"<div class=warn>{' '.join(notes)}</div>"

    sections = []
    for group in (Group.LIKELY_ELIGIBLE, Group.NEEDS_INFO, Group.EXCLUDED):
        chosen = [s for s in result.screens if s.group == group]
        css_class = {"likely_eligible": "eligible", "needs_info": "info",
                     "excluded": "excluded"}[group.value]
        inner = ("".join(card(s, result.sites.get(s.nct_id, ""), css_class, site=result.site_details.get(s.nct_id))
                          for s in chosen)
                 if chosen else "<p class=empty>Nothing in this group.</p>")
        sections.append(f"<section><div class=gh><h2>{GROUP_TITLE[group]}</h2>"
                        f"<em>{len(chosen)}</em></div>"
                        f"<p class=gb>{GROUP_BLURB[group]}</p>{inner}</section>")

    return bar + next_step(result) + worksheet_section(result) + banner + "".join(sections)


def reading_hint(ex: reading.Extracted, replayed: bool = False) -> str:
    """One line under the note: who read it, and what the coordinator still has to do."""
    if replayed:
        who = "the recorded run"
    elif ex.source.startswith("model:"):
        who = f"Gemini ({ex.source.split(':', 1)[1]})"
    else:
        who = "simple rules (no model in use)"
    parts = [f"Read from the note by {who}."]
    if ex.problem:
        parts.append(ex.problem)
    missing = [name for name, value in (("condition", ex.condition), ("ZIP code or city", ex.location()))
               if not value]
    if missing:
        parts.append(f"The note gives no {' and no '.join(missing)}: type {'them' if len(missing) > 1 else 'it'} in.")
    elif ex.city and not ex.state and not ex.zip_code:
        parts.append("Add the state to the city.")
    else:
        parts.append("Check what was read; you can change it before the search.")
    return " ".join(parts)


# ---- a screen running in the background (jobs.py) -----------------------------------------
def busy_text(others: int) -> str:
    """Why a screen may be slower than usual: other screens share the cap on model calls."""
    if others <= 0:
        return ""
    cap = gemini.IN_FLIGHT.limit
    return (f"{others} other screen{'s are' if others > 1 else ' is'} running too"
            + (f", so model calls take turns, {cap} at a time." if cap > 0 else "."))


def job_status(job, running: int) -> dict:
    """What GET /api/screen/<trace> answers, and the page polls for."""
    stage, done, total = job.progress
    tier = gemini.FREE_TIER.is_set()
    return {"trace": job.trace, "state": job.state,
            "stage": {"done": "Done", "error": "Stopped"}.get(job.state, stage),
            "done": done, "total": total, "seconds": round(job.seconds(), 1),
            "error": "" if job.error is None else str(job.error),
            "busy": busy_text(running - (job.state == "running")), "clicks": job.clicks,
            "free_tier": tier, "free_tier_text": gemini.FREE_TIER_TEXT if tier else ""}


def progress_box(job, running: int) -> str:
    """A running screen: what it is doing now, the seconds so far, and a bar for the trials checked."""
    s = job_status(job, running)
    width = round(100 * s["done"] / s["total"]) if s["total"] else 4
    v = job.values
    what = (f"Screening for <b>{html.escape(v.get('condition') or '')}</b> near "
            f"<b>{html.escape(v.get('location') or 'the place in the note')}</b>. The results appear here "
            f"when it is done; this page updates by itself.")
    tier = (f"<div class=warn id=tier>{html.escape(s['free_tier_text'])}</div>" if s["free_tier"]
            else "<div class=warn id=tier hidden></div>")
    return (f"<div class=job id=job data-trace={job.trace}>"
            f"<div class=jobrow><b id=stage>{html.escape(s['stage'])}</b>"
            f"<span id=secs>{s['seconds']:.0f} s</span></div>"
            f"<div class=meter><i id=fill style='width:{width}%'></i></div>"
            f"<p class=jobnote>{what}</p><p class=jobnote id=busy>{html.escape(s['busy'])}</p>{tier}</div>")


def error_box(problem: BaseException) -> tuple[str, int]:
    """What a screen that stopped says, and its HTTP status: the same words the page always used."""
    if isinstance(problem, ValueError):  # input the app cannot use
        return f"<div class=err>{html.escape(str(problem))}</div>", 200
    if isinstance(problem, ModelError):
        return f"<div class=err>Model access: {html.escape(str(problem))}</div>", 500
    return (f"<div class=err>Search failed: {html.escape(str(problem))}. If the network is down, "
            f"<code>python -m app --replay</code> shows the recorded example patients.</div>", 500)


class Handler(BaseHTTPRequestHandler):
    server_version = "TrialSieve"

    def _send(self, body: bytes, code: int = 200, kind: str = "text/html; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _page(self, body: str, code: int = 200, shown=None, head: str = "") -> None:
        """A page; in replay mode with the REPLAY banner for `shown` (one recording), or for all."""
        replays = self.server.replays
        banner = replay_banner([shown] if shown is not None else replays) if replays else ""
        self._send(page(body, banner, replay=bool(replays), head=head), code)

    def _choices(self) -> list:
        """What the picker offers: the example patients, or in replay mode the recorded ones."""
        if self.server.replays:
            return [(r.example_id or str(i), r.title or f"Recorded patient {i + 1}", r.note)
                    for i, r in enumerate(self.server.replays)]
        return [(e.id, e.title, e.note) for e in EXAMPLES + OUTSIDE]

    def _form(self, values: dict, hint: str = "") -> str:
        return form(values, hint, self._choices())

    def _values(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", "replace")
        values = {k: v[0] for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()}
        values.setdefault("location", values.get("zip", ""))  # the field's old name
        values["trace"] = values.get("trace", "") if TRACE_RE.match(values.get("trace", "")) else calllog.new_id()
        return values

    def _recording_for(self, note: str):
        return next((r for r in self.server.replays if r.matches(note)), None)

    def _read_note(self, note: str, trace: str) -> tuple[reading.Extracted, str]:
        if self.server.replays:
            rec = self._recording_for(note)
            if rec is not None:
                return rec.extraction, reading_hint(rec.extraction, replayed=True)
            return reading.extract_by_rules(note), reading_hint(reading.extract_by_rules(note))
        client = None
        if self.server.judge_pref != "mock":
            client = reading.model_client(self.server.call_log, trace,
                                          **({"cache_dir": None} if self.server.no_cache else {}))
        ex = reading.extract(note, client)
        return ex, reading_hint(ex)

    def do_GET(self) -> None:
        path, _, query = self.path.partition("?")
        if path.startswith("/screen/"):
            self._job_page(path.removeprefix("/screen/"))
            return
        if path.startswith("/api/screen/"):
            self._job_json(path.removeprefix("/api/screen/"))
            return
        if path not in ("/", "/index.html"):
            self._page("<p class=err>Not found.</p>", 404)
            return
        chosen = (urllib.parse.parse_qs(query).get("example") or [""])[0]
        if self.server.replays:
            self._replay_home(chosen)
            return
        values, hint = {"trace": calllog.new_id()}, ""
        example = by_id(EXAMPLES + OUTSIDE, chosen) or (EXAMPLES[0] if chosen == "1" and EXAMPLES else None)
        if example is not None:  # the picker without JavaScript, or a link to one example
            ex, hint = self._read_note(example.note, values["trace"])
            values.update(note=example.note, condition=ex.condition, location=ex.location() or example.place,
                          example=example.id)
        self._page(self._form(values, hint))

    def do_POST(self) -> None:
        path = self.path.partition("?")[0]
        values = self._values()
        note = values.get("note", "")
        if path == "/api/extract":
            ex, hint = self._read_note(note, values["trace"]) if note.strip() else (reading.Extracted(), "")
            body = {"condition": ex.condition, "location": ex.location(), "source": ex.source, "hint": hint,
                    **patient_fields(note)}
            self._send(json.dumps(body).encode(), kind="application/json")
            return
        if path == "/extract":
            if not note.strip():
                self._page("<div class=err>Paste a patient summary first.</div>" + self._form(values))
                return
            ex, hint = self._read_note(note, values["trace"])
            values.update(condition=ex.condition or values.get("condition", ""),
                          location=ex.location() or values.get("location", ""))
            self._page(self._form(values, hint))
            return
        if path not in ("/", "/index.html"):
            self._page("<p class=err>Not found.</p>", 404)
            return
        if self.server.replays:
            self._replay(values)
            return
        if note.strip() and not values.get("condition", "").strip():
            ex, hint = self._read_note(note, values["trace"])
            values.update(condition=ex.condition, location=values.get("location") or ex.location())
            self._page("<div class=ok>Check the condition and the place read from the note, then press "
                       "<b>Screen this patient</b>.</div>" + self._form(values, hint))
            return
        self._screen(values)

    def _screen(self, values: dict) -> None:
        """Start the screen in the background, or find the one this click belongs to (jobs.py), and
        send the browser to its page: the progress while it runs, then the results."""
        try:
            top_k = max(1, min(MAX_TOP_K, int(values.get("top_k") or DEFAULT_TOP_K)))
        except ValueError:
            top_k = DEFAULT_TOP_K
        try:
            radius = float(values.get("radius") or 50)
        except ValueError:
            radius = 50.0
        server = self.server

        def work(job) -> object:  # runs in the screen's own thread
            judge = (make_judge(server.judge_pref, cache_dir=None) if server.no_cache
                     else make_judge(server.judge_pref))
            v = job.values
            result = screen(v.get("note", ""), v.get("condition", ""), v.get("location", ""),
                            radius_miles=radius, top_k=top_k, judge=judge, ranker=server.ranker,
                            call_log=server.call_log, trace_id=job.trace, progress=job.update,
                            **entered_values(v))
            print(f"screen {result.trace_id}: {result.stats_line()}", flush=True)
            return result

        job, started = server.jobs.start(values["trace"], screen_key(values, radius, top_k), values, work)
        if not started:
            print(f"screen {job.trace}: the same screen was asked for again ({job.clicks} times); "
                  f"it runs once", flush=True)
        self.send_response(303)
        self.send_header("Location", f"/screen/{job.trace}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _job(self, trace: str):
        return self.server.jobs.get(trace) if TRACE_RE.match(trace) else None

    def _job_page(self, trace: str) -> None:
        """A screen's page: its progress while it runs, then its results, or what stopped it."""
        job = self._job(trace)
        if job is None:
            self._page("<div class=err>This screen is not on this server: it keeps the last 50 screens while "
                       "it runs, and forgets them when it restarts. Screen the patient again.</div>"
                       + self._form({"trace": calllog.new_id()}), 404)
            return
        if job.state == "running":
            self._page(progress_box(job, self.server.jobs.running()) + self._form(job.values), head=REFRESH)
            return
        values = dict(job.values, trace=calllog.new_id())  # for the next screen from this form
        if job.state == "error":
            body, code = error_box(job.error)
            self._page(body + self._form(values), code)
            return
        tier = (f"<div class=warn>{html.escape(gemini.FREE_TIER_TEXT)}</div>"
                if gemini.FREE_TIER.is_set() else "")
        self._page(self._form(values) + f"<div id=results>{tier}{results(job.result)}</div>")

    def _job_json(self, trace: str) -> None:
        job = self._job(trace)
        if job is None:
            self._send(json.dumps({"trace": trace, "state": "missing"}).encode(), 404, kind="application/json")
            return
        self._send(json.dumps(job_status(job, self.server.jobs.running())).encode(), kind="application/json")

    # ---- replay mode ---------------------------------------------------------------------
    @staticmethod
    def _shown(rec) -> dict:
        return {"note": rec.note, "condition": rec.inputs["condition"], "location": rec.inputs["location"],
                "radius": str(int(rec.inputs["radius_miles"])), "top_k": str(rec.inputs["top_k"]),
                "example": rec.example_id}

    def _replay_home(self, chosen: str) -> None:
        replays = self.server.replays
        rec = next((r for r in replays if chosen and r.example_id == chosen), None)
        if rec is None and chosen.isdigit() and 0 < int(chosen) <= len(replays):
            rec = replays[int(chosen) - 1]
        if rec is None and len(replays) == 1:
            rec = replays[0]  # one recording: show it straight away, as before
        if rec is None:
            self._page(self._form({}))
            return
        self._page(self._form(self._shown(rec), reading_hint(rec.extraction, replayed=True)), shown=rec)

    def _replay(self, values: dict) -> None:
        replays = self.server.replays
        rec = self._recording_for(values.get("note", ""))
        changed = ""
        if rec is None and len(replays) == 1:
            rec = replays[0]
            if values.get("note", "").strip():
                changed = ("<div class=warn>The replay has one recorded patient, so it shows that one: the note "
                           "you entered is not the recorded note.</div>")
        if rec is None:
            self._page("<div class=warn>This note was not recorded. The replay has the recorded screens of the "
                       "example patients only: choose one above.</div>" + self._form({}))
            return
        self._page(changed + self._form(self._shown(rec), reading_hint(rec.extraction, replayed=True))
                   + results(rec.result, replayed=True), shown=rec)

    def log_message(self, fmt: str, *args) -> None:
        pass  # keep the console clean; each screen prints one line, and model calls go to the call log


class Server(ThreadingHTTPServer):
    """Python's threading server, with room for many connections at once: its default queue of 5
    turned away (reset) some of 12 forms sent together."""

    request_queue_size = 64


def no_cache_from_env() -> bool:
    """TRIALSIEVE_NO_CACHE=1: the page asks the model again, as `--no-cache` does (a timing test)."""
    return os.environ.get("TRIALSIEVE_NO_CACHE", "").strip().lower() not in ("", "0", "false", "no")


def make_server(host: str = HOST, port: int = PORT, judge_pref: str = "auto", ranker=None,
                replay=None, call_log: calllog.CallLog | None = None, no_cache: bool | None = None):
    """The app's server. `replay`: one recording or a list of them (replay mode), or None (live).
    `no_cache`: ask the model again instead of answering from data/model_cache (default:
    TRIALSIEVE_NO_CACHE)."""
    server = Server((host, port), Handler)
    server.judge_pref = judge_pref
    server.ranker = ranker
    server.replays = [replay] if isinstance(replay, replaying.Recording) else list(replay or [])
    server.call_log = call_log if call_log is not None else calllog.CallLog(
        os.environ.get("TRIALSIEVE_CALL_LOG") or APP_LOG)
    server.jobs = Jobs()  # every screen running, and the last 50 finished
    server.no_cache = no_cache_from_env() if no_cache is None else no_cache
    return server


def load_replays(where: str) -> list:
    """Recordings to serve: every recorded example (no argument), a folder of them, or one file."""
    path = Path(where) if where else replaying.RECORDINGS
    return replaying.load_all(path) if path.is_dir() else [replaying.load(path)]


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m app", description="TrialSieve demo app")
    p.add_argument("--host", default=HOST)
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--judge", choices=["auto", "gemini", "mock"], default="auto",
                   help="auto: Gemini when a key is set up, else the mock (default)")
    p.add_argument("--replay", nargs="?", const="", metavar="FILE_OR_FOLDER",
                   help="serve recorded screens with no network and no key (default: every recorded example "
                        "patient in app/recordings)")
    p.add_argument("--panel", action="store_true",
                   help="screen every example patient as the page does, print a table, write "
                        "results/<date>/demo-panel/ and record each screen for --replay")
    p.add_argument("--record-demo", action="store_true", help=argparse.SUPPRESS)  # the old name of --panel
    p.add_argument("--only", metavar="IDS", help="--panel: only these example patients (ids, comma-separated)")
    p.add_argument("--outside", action="store_true",
                   help="--panel: screen the five notes written outside the team too (app/outside_notes.json)")
    p.add_argument("--top-k", type=int, default=DEFAULT_TOP_K,
                   help=f"--panel: trials to judge per patient (default {DEFAULT_TOP_K}, as on the page)")
    p.add_argument("--max-usd", type=float, help="--panel: no real model call once the run has spent this")
    p.add_argument("--out", metavar="FOLDER",
                   help="--panel: where summary.json, README.md and the call log go (default results/<date>/demo-panel)")
    p.add_argument("--no-record", action="store_true", help="--panel: do not record the screens for --replay")
    p.add_argument("--no-cache", action="store_true",
                   help="ask the model again, so time and cost are a first run's (costs money); for the "
                        "page as for --panel (the page also takes TRIALSIEVE_NO_CACHE=1)")
    a = p.parse_args(argv)

    if a.judge == "gemini" and not configured():
        sys.exit("No model access: run `python -m trialsieve set-key`, or use --judge mock.")
    if a.panel or a.record_demo:
        from . import panel

        every = EXAMPLES + OUTSIDE if a.outside else EXAMPLES
        chosen = every
        if a.only:
            wanted = [x.strip() for x in a.only.split(",") if x.strip()]
            unknown = [x for x in wanted if by_id(EXAMPLES + OUTSIDE, x) is None]
            if unknown:
                sys.exit(f"No example patient {', '.join(unknown)}; the ids are: "
                         f"{', '.join(e.id for e in EXAMPLES + OUTSIDE)}")
            chosen = [by_id(EXAMPLES + OUTSIDE, x) for x in wanted]
        if not 1 <= a.top_k <= MAX_TOP_K:
            sys.exit(f"--top-k must be between 1 and {MAX_TOP_K}")
        command = "python -m app " + " ".join(argv if argv is not None else sys.argv[1:])
        panel.main(chosen, a.judge, a.top_k, Path(a.out) if a.out else panel.default_out(), a.max_usd,
                   record=not a.no_record, no_cache=a.no_cache, merge=len(chosen) < len(every), command=command)
        return
    if a.replay is not None:
        try:
            replays = load_replays(a.replay)
        except (OSError, ValueError, KeyError) as e:
            sys.exit(f"Cannot replay {a.replay or replaying.RECORDINGS}: {e}")
        if not replays:
            sys.exit(f"No recorded example patients in {a.replay or replaying.RECORDINGS}: run "
                     f"`python -m app --panel` first.")
        server = make_server(a.host, a.port, replay=replays)
        when = sorted(r.recorded_at for r in replays)
        print(f"Replay of {len(replays)} recorded screen{'s' if len(replays) > 1 else ''} "
              f"({replaying.eastern(when[0])}"
              + (f" to {replaying.eastern(when[-1])}" if len(when) > 1 else "") + "): no network, no model calls.")
    else:
        from .ranker import default_ranker

        started = time.perf_counter()
        ranker = default_ranker()  # one ranker for every request; its model loads here
        reason = getattr(ranker, "reason", "")
        print(f"Ranker: {ranker.name}" + (f"  ({reason}; see README)" if reason else
              f"  (model loaded in {time.perf_counter() - started:.0f}s)"), flush=True)
        server = make_server(a.host, a.port, judge_pref=a.judge, ranker=ranker, no_cache=a.no_cache or None)
        judge = make_judge(a.judge)
        print(f"Judge: {judge.name}" + ("" if judge.name != "mock" or a.judge == "mock" else
              "  (no model access yet: run `python3 -m trialsieve set-key` to use Gemini)"), flush=True)
        cap = gemini.IN_FLIGHT.limit
        print(f"Model calls are logged to {server.call_log.path}"
              + (f"; at most {cap} at once" if cap > 0 else "")
              + ("; the model cache is off, so every call is asked again and paid" if server.no_cache else ""),
              flush=True)
    print(f"TrialSieve running at http://{a.host}:{server.server_address[1]}  (ctrl-c to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
