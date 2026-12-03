"""The screen a coordinator uses: paste a note, get three groups with evidence.

Run it:

    python -m app                  # live: ClinicalTrials.gov, the ranker, Gemini when set up
    python -m app --judge mock     # the same with no model calls (every rule stays unknown)
    python -m app --replay         # every recorded example patient: no network, no key
    python -m app --panel          # screen every example patient live, print a table, record each

The page offers eight made-up example patients (app/examples.json) in a picker; choosing
one fills the note and reads the condition and place from it, as pasting a note does.

Python's own http.server, no web framework, so a clean checkout runs on any machine with
Python 3.10 or newer. The whole project keeps this property: `trialsieve` has no
dependencies either.

Every verdict on this page carries the sentence from the note it was based on, and
"unknown" is shown as its own state rather than hidden, because a rule we cannot check is
the thing a coordinator most needs to see. Every model call goes to the call log
(`logs/model_calls.jsonl`), and each screen shows its time, model calls and cost.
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

from trialsieve import calllog
from trialsieve.gemini import REPO_ROOT, ModelError, configured, make_judge
from trialsieve.schema import Group

from . import extract as reading
from . import replay as replaying
from .examples import by_id
from .examples import load as load_examples
from .pipeline import screen

HOST, PORT = "127.0.0.1", 8000
APP_LOG = REPO_ROOT / "logs" / "model_calls.jsonl"  # TRIALSIEVE_CALL_LOG overrides it

# Trials judged per screen unless the form says otherwise ("Max trials to screen"); the
# panel uses it too. Why this number: results/2026-12-03/demo-panel/README.md.
DEFAULT_TOP_K = 15
MAX_TOP_K = 40

EXAMPLES = load_examples()  # the made-up patients the picker offers (app/examples.json)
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
"""

# Reads the note as soon as it is pasted, and fills the two fields the coordinator has not
# typed in. Without JavaScript, the "Read the note" button does the same on the server.
JS = """
(function () {
  var f = document.querySelector('form.screen');
  if (!f || !window.fetch || !window.URLSearchParams) return;
  var note = f.elements.note, cond = f.elements.condition, loc = f.elements.location;
  var hint = document.getElementById('readhint');
  [cond, loc].forEach(function (el) { el.addEventListener('input', function () { el.dataset.typed = '1'; }); });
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
      [cond, loc].forEach(function (el) { el.value = ''; delete el.dataset.typed; });
      last = '';
      read();
    });
  }
})();
"""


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


def page(body: str, banner: str = "", replay: bool = False) -> bytes:
    title = "TrialSieve (replay)" if replay else "TrialSieve"
    return (f"<!doctype html><html lang=en><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{title}</title><style>{CSS}</style>"
            f"<body><div class=wrap>{banner}<h1>TrialSieve <span>pre-screening</span></h1>"
            f"<p class=sub>Paste a de-identified patient summary. Every verdict shows the sentence "
            f"it came from, and says <b>unknown</b> when the note is silent.</p>{body}"
            f"</div><script>{JS}</script></body></html>").encode()


def picker(choices: list, selected: str = "") -> str:
    """The example patients, as (id, title, note). Works without JavaScript: Use reloads the page."""
    if not choices:
        return ""
    options = "".join(
        f"<option value=\"{html.escape(cid)}\" data-note=\"{html.escape(note)}\""
        f"{' selected' if cid == selected else ''}>{html.escape(title)}</option>"
        for cid, title, note in choices)
    return (f"<div class=pick><label for=example>Example patients (made up)</label>"
            f"<div class=pickrow><select id=example name=example form=pick>"
            f"<option value=\"\">Choose one to fill in its note</option>{options}</select>"
            f"<button type=submit form=pick class=ghost id=use>Use</button></div></div>")


def form(values: dict, hint: str = "", choices: list | None = None) -> str:
    g = lambda k, d="": html.escape(str(values.get(k) or d))
    radius = str(values.get("radius") or "50")
    options = "".join(
        f"<option value={m}{' selected' if radius == m else ''}>{m} miles</option>"
        for m in ("10", "25", "50", "100"))
    choices = [(e.id, e.title, e.note) for e in EXAMPLES] if choices is None else choices
    note = " ".join(str(values.get("note") or "").split())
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


def card(scr, where: str, css_class: str) -> str:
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
    return (f"<div class='card {css_class}'>"
            f"<h3><a href='{link}' target=_blank rel=noopener>{html.escape(scr.title or scr.nct_id)}</a></h3>"
            f"<p class=where>{html.escape(scr.nct_id)} &middot; {html.escape(where or 'site unknown')}</p>"
            f"{why}{checks}"
            f"<details><summary>Every rule and its evidence</summary>{rules_table(scr)}</details></div>")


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
        inner = ("".join(card(s, result.sites.get(s.nct_id, ""), css_class) for s in chosen)
                 if chosen else "<p class=empty>Nothing in this group.</p>")
        sections.append(f"<section><div class=gh><h2>{GROUP_TITLE[group]}</h2>"
                        f"<em>{len(chosen)}</em></div>"
                        f"<p class=gb>{GROUP_BLURB[group]}</p>{inner}</section>")

    sheet = result.worksheet()
    href = "data:text/markdown;base64," + base64.b64encode(sheet.encode()).decode()
    name = re.sub(r"[^A-Za-z0-9]+", "-", result.place.zip_code or result.place.city).strip("-") or "patient"
    worksheet = (f"<section><div class=gh><h2>Screening worksheet</h2></div>"
                 f"<p class=gb>One page to take to the chart.</p>"
                 f"<div class=ws>{html.escape(sheet)}</div>"
                 f"<a class=dl href='{href}' download='worksheet-{name}.md'>"
                 f"Download worksheet</a></section>")

    return bar + banner + "".join(sections) + worksheet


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
        parts.append("Check both fields; you can change them before the search.")
    return " ".join(parts)


class Handler(BaseHTTPRequestHandler):
    server_version = "TrialSieve"

    def _send(self, body: bytes, code: int = 200, kind: str = "text/html; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _page(self, body: str, code: int = 200, shown=None) -> None:
        """A page; in replay mode with the REPLAY banner for `shown` (one recording), or for all."""
        replays = self.server.replays
        banner = replay_banner([shown] if shown is not None else replays) if replays else ""
        self._send(page(body, banner, replay=bool(replays)), code)

    def _choices(self) -> list:
        """What the picker offers: the example patients, or in replay mode the recorded ones."""
        if self.server.replays:
            return [(r.example_id or str(i), r.title or f"Recorded patient {i + 1}", r.note)
                    for i, r in enumerate(self.server.replays)]
        return [(e.id, e.title, e.note) for e in EXAMPLES]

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
            client = reading.model_client(self.server.call_log, trace)
        ex = reading.extract(note, client)
        return ex, reading_hint(ex)

    def do_GET(self) -> None:
        path, _, query = self.path.partition("?")
        if path not in ("/", "/index.html"):
            self._page("<p class=err>Not found.</p>", 404)
            return
        chosen = (urllib.parse.parse_qs(query).get("example") or [""])[0]
        if self.server.replays:
            self._replay_home(chosen)
            return
        values, hint = {"trace": calllog.new_id()}, ""
        example = by_id(EXAMPLES, chosen) or (EXAMPLES[0] if chosen == "1" and EXAMPLES else None)
        if example is not None:  # the picker without JavaScript, or a link to one example
            ex, hint = self._read_note(example.note, values["trace"])
            values.update(note=example.note, condition=ex.condition, location=ex.location(), example=example.id)
        self._page(self._form(values, hint))

    def do_POST(self) -> None:
        path = self.path.partition("?")[0]
        values = self._values()
        note = values.get("note", "")
        if path == "/api/extract":
            ex, hint = self._read_note(note, values["trace"]) if note.strip() else (reading.Extracted(), "")
            body = {"condition": ex.condition, "location": ex.location(), "source": ex.source, "hint": hint}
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
        trace = values["trace"]
        with self.server.lock:  # a trace is one screen: a resubmitted form gets a new one
            if trace in self.server.screened:
                trace = calllog.new_id()
            self.server.screened.add(trace)
        values["trace"] = calllog.new_id()  # for the next screen from this form
        try:
            top_k = max(1, min(MAX_TOP_K, int(values.get("top_k") or DEFAULT_TOP_K)))
        except ValueError:
            top_k = DEFAULT_TOP_K
        try:
            radius = float(values.get("radius") or 50)
        except ValueError:
            radius = 50.0
        try:
            result = screen(values.get("note", ""), values.get("condition", ""), values.get("location", ""),
                            radius_miles=radius, top_k=top_k, judge=make_judge(self.server.judge_pref),
                            ranker=self.server.ranker, call_log=self.server.call_log, trace_id=trace)
        except ValueError as problem:
            self._page(f"<div class=err>{html.escape(str(problem))}</div>" + self._form(values))
            return
        except ModelError as problem:
            self._page(f"<div class=err>Model access: {html.escape(str(problem))}</div>" + self._form(values), 500)
            return
        except Exception as problem:  # a demo should explain itself, not show a stack trace
            self._page(f"<div class=err>Search failed: {html.escape(str(problem))}. If the network is down, "
                       f"<code>python -m app --replay</code> shows the recorded example patients.</div>"
                       + self._form(values), 500)
            return
        print(f"screen {result.trace_id}: {result.stats_line()}", flush=True)
        self._page(self._form(values) + results(result))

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


def make_server(host: str = HOST, port: int = PORT, judge_pref: str = "auto", ranker=None,
                replay=None, call_log: calllog.CallLog | None = None):
    """The app's server. `replay`: one recording or a list of them (replay mode), or None (live)."""
    import threading

    server = ThreadingHTTPServer((host, port), Handler)
    server.judge_pref = judge_pref
    server.ranker = ranker
    server.replays = [replay] if isinstance(replay, replaying.Recording) else list(replay or [])
    server.call_log = call_log if call_log is not None else calllog.CallLog(
        os.environ.get("TRIALSIEVE_CALL_LOG") or APP_LOG)
    server.screened = set()
    server.lock = threading.Lock()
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
    p.add_argument("--top-k", type=int, default=DEFAULT_TOP_K,
                   help=f"--panel: trials to judge per patient (default {DEFAULT_TOP_K}, as on the page)")
    p.add_argument("--max-usd", type=float, help="--panel: no real model call once the run has spent this")
    p.add_argument("--out", metavar="FOLDER",
                   help="--panel: where summary.json, README.md and the call log go (default results/<date>/demo-panel)")
    p.add_argument("--no-record", action="store_true", help="--panel: do not record the screens for --replay")
    p.add_argument("--no-cache", action="store_true",
                   help="--panel: ask the model again, so time and cost are a first run's (costs money)")
    a = p.parse_args(argv)

    if a.judge == "gemini" and not configured():
        sys.exit("No model access: run `python -m trialsieve set-key`, or use --judge mock.")
    if a.panel or a.record_demo:
        from . import panel

        chosen = EXAMPLES
        if a.only:
            wanted = [x.strip() for x in a.only.split(",") if x.strip()]
            unknown = [x for x in wanted if by_id(EXAMPLES, x) is None]
            if unknown:
                sys.exit(f"No example patient {', '.join(unknown)}; the ids are: {', '.join(e.id for e in EXAMPLES)}")
            chosen = [by_id(EXAMPLES, x) for x in wanted]
        if not 1 <= a.top_k <= MAX_TOP_K:
            sys.exit(f"--top-k must be between 1 and {MAX_TOP_K}")
        panel.main(chosen, a.judge, a.top_k, Path(a.out) if a.out else panel.default_out(), a.max_usd,
                   record=not a.no_record, no_cache=a.no_cache, merge=len(chosen) < len(EXAMPLES))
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
        server = make_server(a.host, a.port, judge_pref=a.judge, ranker=ranker)
        judge = make_judge(a.judge)
        print(f"Judge: {judge.name}" + ("" if judge.name != "mock" or a.judge == "mock" else
              "  (no model access yet: run `python3 -m trialsieve set-key` to use Gemini)"), flush=True)
        print(f"Model calls are logged to {server.call_log.path}", flush=True)
    print(f"TrialSieve running at http://{a.host}:{server.server_address[1]}  (ctrl-c to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
