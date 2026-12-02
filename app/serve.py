"""The screen a coordinator uses: paste a note, get three groups with evidence.

Run it:

    python -m app

Python's own http.server, no web framework and nothing to install, so a clean
checkout runs on any machine with Python 3.10 or newer. The whole project keeps
this property: `trialsieve` has no dependencies either.

Every verdict on this page carries the sentence from the note it was based on,
and "unknown" is shown as its own state rather than hidden, because a rule we
cannot check is the thing a coordinator most needs to see.
"""
from __future__ import annotations

import base64
import html
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from trialsieve.gemini import configured, make_judge
from trialsieve.schema import Group

from .pipeline import screen
from .ranker import default_ranker

HOST, PORT = "127.0.0.1", 8000

EXAMPLE = ("45-year-old woman with HER2-positive metastatic breast cancer, diagnosed 2024. "
           "ECOG performance status 1. Prior treatment with trastuzumab and pertuzumab. "
           "No brain metastases. Lives in Brooklyn, NY 11215.")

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
.row{display:flex;gap:12px}.row>div{flex:1}
button{margin-top:18px;padding:10px 20px;background:#23221f;color:#fff;border:0;border-radius:6px;
  font:inherit;font-weight:600;cursor:pointer}
button:hover{background:#3d3b36}
.hint{font-size:12px;color:#8a8880;font-weight:400}
.bar{display:flex;flex-wrap:wrap;gap:20px;background:#fff;border:1px solid #e3e1db;border-radius:10px;
  padding:14px 18px;margin-bottom:8px;font-size:13px}
.bar b{display:block;font-size:17px;font-weight:600}
.bar span{color:#6b6963}
.warn{background:#fdf6e3;border:1px solid #e8d9a8;border-radius:8px;padding:12px 16px;
  margin:16px 0 24px;font-size:13px;color:#6b5a1f}
.err{background:#fdeeec;border:1px solid #f0c8c2;border-radius:8px;padding:12px 16px;
  margin-bottom:20px;font-size:14px;color:#8c2f22}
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


def page(body: str) -> bytes:
    return (f"<!doctype html><html lang=en><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>TrialSieve</title><style>{CSS}</style>"
            f"<body><div class=wrap><h1>TrialSieve <span>pre-screening</span></h1>"
            f"<p class=sub>Paste a de-identified patient summary. Every verdict shows the sentence "
            f"it came from, and says <b>unknown</b> when the note is silent.</p>{body}"
            f"</div></body></html>").encode()


def form(values: dict) -> str:
    g = lambda k, d="": html.escape(str(values.get(k) or d))
    radius = str(values.get("radius") or "50")
    options = "".join(
        f"<option value={m}{' selected' if radius == m else ''}>{m} miles</option>"
        for m in ("10", "25", "50", "100"))
    return f"""<form method=post action=/>
<label>Patient summary <span class=hint>de-identified; no names, no MRN</span></label>
<textarea name=note placeholder="{html.escape(EXAMPLE)}">{g('note')}</textarea>
<div class=row>
  <div><label>Condition to search</label>
    <input name=condition value="{g('condition')}" placeholder="breast cancer"></div>
  <div><label>Patient ZIP <span class=hint>read from the note if present</span></label>
    <input name=zip value="{g('zip')}" placeholder="11215"></div>
  <div><label>Within</label><select name=radius>{options}</select></div>
  <div><label>Max trials to screen</label>
    <input name=top_k value="{g('top_k', '15')}"></div>
</div>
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
        checks = (f"<details><summary>{len(scr.to_check)} rules to check in the chart</summary>"
                  f"<ul>{items}{more}</ul></details>")
    return (f"<div class='card {css_class}'>"
            f"<h3><a href='{link}' target=_blank rel=noopener>{html.escape(scr.title or scr.nct_id)}</a></h3>"
            f"<p class=where>{html.escape(scr.nct_id)} &middot; {html.escape(where or 'site unknown')}</p>"
            f"{why}{checks}"
            f"<details><summary>Every rule and its evidence</summary>{rules_table(scr)}</details></div>")


def results(result) -> str:
    counts = result.counts()
    bar = (f"<div class=bar>"
           f"<div><b>{result.searched}</b><span>found within {result.radius_miles:.0f} miles</span></div>"
           f"<div><b>{len(result.screens)}</b><span>screened</span></div>"
           f"<div><b>{counts['likely_eligible']}</b><span>likely eligible</span></div>"
           f"<div><b>{counts['needs_info']}</b><span>needs information</span></div>"
           f"<div><b>{counts['excluded']}</b><span>excluded</span></div>"
           f"<div><b>{result.seconds:.1f}s</b><span>{result.model_calls} model calls</span></div>"
           f"</div>")

    notes = [f"Ranking: <b>{html.escape(result.ranker_name)}</b>. Judge: "
             f"<b>{html.escape(result.judge_name)}</b>."]
    if result.judge_name == "mock":
        notes.append("The mock judge answers <b>unknown</b> to every rule, so nothing can reach "
                     "<b>likely eligible</b> yet. Code rules for age, sex and recruiting status are real.")
    if result.ranker_name == "nearest-first":
        why = f" ({html.escape(result.ranker_note)})" if result.ranker_note else ""
        notes.append(f"Trials are ordered by distance, not by fit{why}.")
    if result.model_errors:
        notes.append(f"<b>{result.model_errors}</b> model calls failed (network or quota), so those trials "
                     f"show every rule as unknown. Try again in a minute.")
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
    worksheet = (f"<section><div class=gh><h2>Screening worksheet</h2></div>"
                 f"<p class=gb>One page to take to the chart.</p>"
                 f"<div class=ws>{html.escape(sheet)}</div>"
                 f"<a class=dl href='{href}' download='worksheet-{result.place.zip_code}.md'>"
                 f"Download worksheet</a></section>")

    return bar + banner + "".join(sections) + worksheet


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, code: int = 200) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path not in ("/", "/index.html"):
            self._send(page("<p class=err>Not found.</p>"), 404)
            return
        self._send(page(form({})))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", "replace")
        values = {k: v[0] for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()}
        try:
            top_k = max(1, min(40, int(values.get("top_k") or 15)))
        except ValueError:
            top_k = 15
        try:
            result = screen(values.get("note", ""), values.get("condition", ""),
                            zip_code=values.get("zip", ""),
                            radius_miles=float(values.get("radius") or 50),
                            top_k=top_k, judge=make_judge(),
                            ranker=getattr(self.server, "ranker", None))
        except ValueError as problem:
            self._send(page(f"<div class=err>{html.escape(str(problem))}</div>" + form(values)))
            return
        except Exception as problem:  # a demo should explain itself, not show a stack trace
            self._send(page(f"<div class=err>Search failed: {html.escape(str(problem))}</div>"
                            + form(values)), 500)
            return
        self._send(page(form(values) + results(result)))

    def log_message(self, fmt: str, *args) -> None:
        pass  # keep the console clean; workstream 4 does the real logging


def main(host: str = HOST, port: int = PORT) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    started = time.perf_counter()
    server.ranker = default_ranker()  # one ranker for every request; its model loads here
    reason = getattr(server.ranker, "reason", "")
    print(f"Ranker: {server.ranker.name}" + (f"  ({reason}; see README)" if reason else
          f"  (model loaded in {time.perf_counter() - started:.0f}s)"), flush=True)
    print(f"TrialSieve running at http://{host}:{port}  (ctrl-c to stop)")
    judge = make_judge()
    print(f"Judge: {judge.name}" + ("" if configured() else
          "  (no model access yet: run `python3 -m trialsieve set-key` to use Gemini)"), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
