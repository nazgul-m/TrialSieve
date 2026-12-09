"""Hand-label a rule sheet in the browser, one rule at a time, from the keyboard.

    python -m trialsieve label --sheet labels/jules_10_pairs.csv
    open http://127.0.0.1:8010

Reads the CSV from `python -m trialsieve label-sheet` and the patient notes from the
`.notes.md` file next to it, and writes every label straight back to the CSV (no
export step, nothing lost if the tab closes). Standard library only, local only.

Relabel mode (`--relabel`, Dec 9) shows only the rules a labeler marked unknown, with the
narrow definitions below, and saves to a new sheet next to the first one
(`labels/apoorva_10_pairs_relabel.csv`). The first sheet is never written; the new one keeps
the first label in its own column (`old_label`). `agree --labels <sheet> <relabel sheet>`
then scores the new labels where there are some and the first ones elsewhere.

The page never shows the experts' verdict or any model answer, so the labels stay
independent of what they are used to score.
"""
from __future__ import annotations

import csv
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LABELS = ("met", "not_met", "unknown", "not_applicable")
COLUMNS = ["patient_id", "nct_id", "rule_id", "kind", "context", "rule", "label", "quote", "comment"]
RELABEL_SUFFIX = "_relabel"
OLD_LABEL = "old_label"
RELABEL_COLUMNS = COLUMNS + [OLD_LABEL]

# The four labels, narrowly (Dec 9, after the TA's note that most rules marked unknown have an
# answer in the note). The labeling guide, labels/README.md, uses the same words; a test checks.
DEFINITIONS = [
    ("met", "Met: the note shows the rule is true for this patient, in its own words or by clear "
            "implication (a definition, a named drug or procedure, a number inside the rule's range). "
            "For an exclusion rule, met means the exclusion applies and the patient is out. Quote the words."),
    ("not_met", "Not met: the note shows the rule is false for this patient: a stated negative, a number "
                "outside the range, a different diagnosis, stage or plan, a date outside the window, or a "
                "history or medication list that leaves it out. Quote the words."),
    ("not_applicable", "Not applicable: the rule cannot apply to this patient. It is written for a group they "
                       "would not join (controls, another cohort, fertile women when the patient is 79), it is "
                       "one option of a list the patient already meets another way, it is about what happens "
                       "during the study (a reaction to the first dose), or it is about consent, willingness or "
                       "the ability to follow the study, which the coordinator checks at enrollment. No quote."),
    ("unknown", "Unknown: nothing in the note bears on the rule, even by clear implication. Use it last, only "
                "after looking for the six kinds of evidence below. Typical: a lab value, score or measurement "
                "the note never gives, or an event that no sentence and no list touches."),
]
EVIDENCE = [
    "A stated negative that covers the rule: \"past medical history is non-significant\", \"does not have any "
    "signs of dementia\", \"takes no other medications\".",
    "A number or result to check against the rule: \"EF of 65%\" against \"ejection fraction between 15% and "
    "40%\"; a normal PT, PTT and INR against \"uncorrected coagulopathy\".",
    "A history, treatment or medication list: a long-term disease, major procedure or regular drug that is not "
    "on the list is absent. A list does not answer one-off or rarely charted facts (an allergy to a device "
    "material, another study).",
    "A date or time: \"the most recent just 1 month ago\", \"recently diagnosed\" or \"is offered Levodopa\" "
    "answers a window such as \"within 60 days\" or \"on the therapy for 6 months or longer\".",
    "What a finding means by definition: metastases to the adrenal glands are distant metastases; mitral valve "
    "prolapse with regurgitation is primary mitral regurgitation.",
    "The patient's situation or plan: \"now prepared to undergo mitral valve repair/replacement surgery\" "
    "answers \"eligible for a mitral surgery intervention\" (met).",
]
PARTS = ("A rule joined by \"or\" is met when one option is shown, not met only when every option is shown "
         "false, and otherwise unknown. A rule joined by \"and\" is met only when every part is shown, not met "
         "when one part is shown false, and otherwise unknown.")


def relabel_path(sheet: str | Path) -> Path:
    """Where relabel mode saves: labels/apoorva_10_pairs.csv -> labels/apoorva_10_pairs_relabel.csv."""
    p = Path(sheet)
    return p.with_name(f"{p.stem}{RELABEL_SUFFIX}.csv")


def make_relabel_sheet(sheet: str | Path, out: str | Path | None = None) -> Path:
    """A new sheet holding only the rules the labeler marked unknown, to label them again.

    Each row keeps its rule and comment, starts with an empty label and quote, and keeps the
    first label in `old_label`. The first sheet is only read. If the new sheet exists already it
    is kept as it is, so labeling resumes where it stopped.
    """
    src = Path(sheet)
    dest = Path(out) if out else relabel_path(src)
    if dest.resolve() == src.resolve():
        raise ValueError("the relabel sheet must be a new file, not the sheet itself")
    if dest.exists():
        return dest
    with open(src, newline="") as f:
        rows = [dict(r) for r in csv.DictReader(f)]
    unknown = [r for r in rows if (r.get("label") or "").strip().lower() == "unknown"]
    if not unknown:
        raise ValueError(f"{src} has no rule labeled unknown, so there is nothing to relabel")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RELABEL_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in unknown:
            w.writerow({**r, "label": "", "quote": "", OLD_LABEL: r["label"].strip()})
    tmp.replace(dest)
    return dest


def read_notes(path: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Patient notes (`## <patient_id>` sections) and trial titles (`- NCT...: title` under `# Trials`)."""
    notes: dict[str, str] = {}
    titles: dict[str, str] = {}
    if not path.exists():
        return notes, titles
    section, current, buf = None, None, []
    for line in path.read_text().splitlines():
        if line.startswith("# "):
            if current:
                notes[current] = "\n".join(buf).strip()
            section, current, buf = line[2:].strip().lower(), None, []
        elif line.startswith("## ") and section == "patient notes":
            if current:
                notes[current] = "\n".join(buf).strip()
            current, buf = line[3:].strip(), []
        elif section == "trials":
            m = re.match(r"- (NCT\d{8}): (.*)", line)
            if m:
                titles[m.group(1)] = m.group(2).strip()
        elif current:
            buf.append(line)
    if current:
        notes[current] = "\n".join(buf).strip()
    return notes, titles


def notes_path(sheet: str | Path) -> Path:
    """The notes file of a sheet; a relabel sheet uses its first sheet's notes when it has none."""
    p = Path(sheet)
    own = p.with_suffix(".notes.md")
    if not own.exists() and p.stem.endswith(RELABEL_SUFFIX):
        first = p.with_name(p.stem[: -len(RELABEL_SUFFIX)] + ".notes.md")
        if first.exists():
            return first
    return own


class Sheet:
    def __init__(self, path: str | Path, notes: str | Path | None = None):
        self.path = Path(path)
        with open(self.path, newline="") as f:
            reader = csv.DictReader(f)
            self.rows = [dict(r) for r in reader]
            self.columns = list(reader.fieldnames or COLUMNS)  # saved as read, so no column is lost
        self.notes_file = Path(notes) if notes else notes_path(self.path)
        self.notes, self.titles = read_notes(self.notes_file)
        self.relabel = OLD_LABEL in self.columns
        self.lock = threading.Lock()

    def filled(self) -> int:
        return sum(1 for r in self.rows if (r.get("label") or "").strip())

    def save(self, index: int, label: str, quote: str, comment: str) -> None:
        if label and label not in LABELS:
            raise ValueError(f"bad label {label!r}")
        with self.lock:
            row = self.rows[index]
            row["label"], row["quote"], row["comment"] = label, quote.strip(), comment.strip()
            tmp = self.path.with_suffix(".csv.tmp")
            with open(tmp, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=self.columns, extrasaction="ignore")
                w.writeheader()
                w.writerows(self.rows)
            tmp.replace(self.path)

    def payload(self) -> dict:
        """What the page gets: the sheet's own rows, notes and trial titles, and the definitions.
        Nothing from a model or the experts."""
        return {"sheet": self.path.name, "rows": self.rows, "notes": self.notes, "titles": self.titles,
                "relabel": self.relabel, "definitions": [{"label": k, "text": t} for k, t in DEFINITIONS],
                "evidence": EVIDENCE, "parts": PARTS}


def handler_for(sheet: Sheet):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: bytes, ctype: str, code: int = 200) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/data":
                self._send(json.dumps(sheet.payload()).encode(), "application/json")
            elif self.path in ("/", "/index.html"):
                self._send(PAGE.encode(), "text/html; charset=utf-8")
            else:
                self._send(b"not found", "text/plain", 404)

        def do_POST(self) -> None:
            if self.path != "/save":
                self._send(b"not found", "text/plain", 404)
                return
            try:
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                sheet.save(int(d["index"]), d.get("label", ""), d.get("quote", ""), d.get("comment", ""))
                body = {"ok": True, "filled": sheet.filled(), "total": len(sheet.rows)}
                self._send(json.dumps(body).encode(), "application/json")
            except (ValueError, KeyError, IndexError) as e:
                self._send(json.dumps({"ok": False, "error": str(e)}).encode(), "application/json", 400)

        def log_message(self, fmt: str, *args) -> None:
            pass

    return Handler


def serve(sheet_path: str | Path, host: str = "127.0.0.1", port: int = 8010, relabel: bool = False,
          out: str | Path | None = None) -> None:
    notes = None
    if relabel:
        try:
            path = make_relabel_sheet(sheet_path, out)
        except ValueError as e:
            raise SystemExit(str(e)) from None
        print(f"Relabel: the rules marked unknown in {sheet_path}; new labels go to {path} "
              f"({sheet_path} is not changed)", flush=True)
        notes, sheet_path = notes_path(sheet_path), path  # the first sheet's notes, wherever --out points
    sheet = Sheet(sheet_path, notes)
    missing = sorted({r["patient_id"] for r in sheet.rows} - set(sheet.notes))
    if missing:
        raise SystemExit(f"No note for {', '.join(missing)} in {sheet.notes_file}")
    server = ThreadingHTTPServer((host, port), handler_for(sheet))
    print(f"Labeling {sheet.path} ({sheet.filled()} of {len(sheet.rows)} rules done) at http://{host}:{port}"
          "  (ctrl-c to stop; every label is saved to the CSV as you go)", flush=True)
    server.serve_forever()


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TrialSieve labels</title>
<style>
:root{--bg:#fff;--fg:#1d2330;--muted:#5d6675;--line:#dfe3ea;--card:#f6f7f9;--acc:#2856c7;
--inc:#1f7a4d;--exc:#b4312b;--met:#1f7a4d;--not:#b4312b;--unk:#8a6d00;--na:#6b7280;--mark:#fff1a8}
@media (prefers-color-scheme:dark){:root{--bg:#14171d;--fg:#e8ebf1;--muted:#9aa3b2;--line:#2b313b;
--card:#1c2028;--acc:#7fa2ff;--inc:#5cc98f;--exc:#ff8a80;--met:#5cc98f;--not:#ff8a80;--unk:#e6c45c;--na:#9aa3b2;--mark:#5a4a00}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:var(--bg);color:var(--fg)}
header{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 18px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header b{font-size:15px}.bar{flex:1;min-width:160px;height:8px;background:var(--card);border-radius:4px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--acc);width:0}#saved{color:var(--muted);font-size:13px;min-width:70px}
main{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;padding:16px 18px;max-width:1400px;margin:0 auto}
@media (max-width:860px){main{grid-template-columns:1fr}#notebox{position:static;max-height:none}}
.panel{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
#notebox{position:sticky;top:64px;max-height:calc(100vh - 84px);overflow:auto}
#note{white-space:pre-wrap;font-size:16px;line-height:1.6;cursor:text}#note mark{background:var(--mark);color:inherit;border-radius:2px}
.k{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 6px}
.pair{font-size:14px;color:var(--muted)}.pair a{color:var(--acc)}
.badge{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.05em;padding:2px 8px;border-radius:4px;color:#fff}
.badge.inclusion{background:var(--inc)}.badge.exclusion{background:var(--exc)}
#ctx{color:var(--muted);margin-top:8px}#rule{font-size:20px;line-height:1.4;margin:6px 0 10px}
#hint{font-size:14px;color:var(--muted);margin-bottom:12px}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px}
button{font:inherit;text-align:left;padding:10px 12px;border-radius:6px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}
button:hover{border-color:var(--acc)}button.on{outline:3px solid var(--acc);outline-offset:-1px}
button kbd{font:12px ui-monospace,Menlo,monospace;border:1px solid var(--line);border-radius:3px;padding:0 5px;margin-right:6px;color:var(--muted)}
button small{display:block;color:var(--muted);font-size:13px}
#quote{margin:12px 0 4px;padding:8px 10px;border-left:3px solid var(--acc);background:var(--bg);min-height:38px}
#quote.empty{color:var(--muted);border-left-color:var(--line)}
#msg{min-height:22px;font-size:14px;color:var(--exc)}
#comment{width:100%;font:inherit;padding:8px;border-radius:6px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}
.nav{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}.nav button{flex:1;min-width:120px;text-align:center}
#list{margin-top:14px;max-height:340px;overflow:auto;border-top:1px solid var(--line);padding-top:8px}
#list div{display:flex;gap:8px;align-items:baseline;padding:3px 4px;border-radius:4px;cursor:pointer;font-size:13px}
#list div.cur{background:var(--bg);outline:1px solid var(--acc)}#list span.d{flex:none;width:92px;font-weight:600}
.met{color:var(--met)}.not_met{color:var(--not)}.unknown{color:var(--unk)}.not_applicable{color:var(--na)}.none{color:var(--muted)}
details{margin-top:14px;font-size:14px;color:var(--muted)}details[open]{color:var(--fg)}
#defs dl{margin:8px 0}#defs dd{margin:0 0 8px 0}#defs ol{margin:4px 0 8px;padding-left:22px}#defs li{margin-bottom:4px}
#banner{max-width:1400px;margin:12px auto 0;padding:10px 16px;border:1px solid var(--acc);border-radius:8px;background:var(--card)}
</style></head><body>
<header><b id="title">Labels</b><div class="bar"><i id="prog"></i></div><span id="count"></span><span id="saved"></span></header>
<div id="banner" hidden></div>
<main>
<section class="panel" id="notebox"><p class="k">Patient note <span id="pid"></span> &middot; select words to quote them (Shift adds a second piece)</p><div id="note"></div></section>
<section>
<div class="panel">
<div class="pair" id="pair"></div>
<div style="margin-top:10px"><span class="badge" id="kind"></span> <span class="pair" id="rid"></span></div>
<div id="ctx"></div><div id="rule"></div><div id="hint"></div>
<div class="btns" id="btns"></div>
<div id="quote" class="empty"></div><div id="msg"></div>
<input id="comment" placeholder="Comment (C), e.g. rule split badly. Enter saves." autocomplete="off">
<div class="nav"><button id="prev">&larr; Previous</button><button id="next">Next &rarr;</button><button id="todo">Next unlabeled (N)</button></div>
<div id="list"></div>
<details id="how"><summary>How to label (definitions)</summary><p>Decide from the note only.</p><div id="defs"></div><p>Met and not met need a quote: select the words in the note. Keys: 1 to 4 label, arrows move, N next unlabeled, C comment, Esc clears the quote. Full guide with examples: labels/README.md.</p></details>
</div></section></main>
<script>
const S={rows:[],notes:{},titles:{},i:0,quote:"",pending:null};
const $=id=>document.getElementById(id);
const NAMES={inclusion:[["met","Met","the note shows it is true"],["not_met","Not met","the note shows it is false"],["unknown","Unknown","nothing in the note bears on it"],["not_applicable","Not applicable","another group, during the study, or consent"]],
exclusion:[["met","Applies (met)","the patient is out"],["not_met","Does not apply","the note shows it is false"],["unknown","Unknown","nothing in the note bears on it"],["not_applicable","Not applicable","another group, during the study, or consent"]]};
const SHORT={met:"met",not_met:"not met",unknown:"unknown",not_applicable:"n/a"};
const esc=s=>s.replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function norm(s){return s.replace(/\s+/g," ").trim()}
async function load(){const r=await fetch("/data");const d=await r.json();Object.assign(S,d);$("title").textContent=(d.relabel?"Relabel: ":"")+d.sheet;
 defs(d);if(d.relabel){$("how").open=true;const b=$("banner");b.hidden=false;
  b.innerHTML="<b>Relabel.</b> These are the "+d.rows.length+" rules you marked unknown. Label each again with the definitions under the rule: unknown only when nothing in the note bears on the rule, even by clear implication. New labels save to "+esc(d.sheet)+"; your first sheet does not change."}
 const first=S.rows.findIndex(r=>!r.label);S.i=first<0?0:first;show()}
function defs(d){$("defs").innerHTML="<dl>"+(d.definitions||[]).map(x=>"<dd><b class='"+x.label+"'>"+esc(x.text.split(":")[0])+"</b>:"+esc(x.text.slice(x.text.indexOf(":")+1))+"</dd>").join("")+"</dl>"
 +"<p><b>Before you choose unknown</b>, look for these six kinds of evidence. Each one answers the rule:</p><ol>"+(d.evidence||[]).map(x=>"<li>"+esc(x)+"</li>").join("")+"</ol>"
 +(d.parts?"<p>"+esc(d.parts)+"</p>":"")}
function pairs(){const seen=[];S.rows.forEach(r=>{const k=r.patient_id+" "+r.nct_id;if(!seen.includes(k))seen.push(k)});return seen}
function progress(){const n=S.rows.filter(r=>r.label).length;$("prog").style.width=(100*n/S.rows.length)+"%";$("count").textContent=n+" of "+S.rows.length+" rules"}
function highlight(note,quote){let h=esc(note);if(!quote)return h;
 for(const piece of quote.split(/\s*\.\.\.\s*/)){const p=norm(piece);if(!p)continue;
  const words=p.split(" ").map(w=>w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"));
  const re=new RegExp(words.join("\\s+"),"i");h=h.replace(re,m=>"<mark>"+m+"</mark>")}return h}
function show(){const r=S.rows[S.i];const ps=pairs();const k=r.patient_id+" "+r.nct_id;
 $("pid").textContent=r.patient_id;$("note").innerHTML=highlight(S.notes[r.patient_id]||"(no note)",r.quote);
 const t=S.titles[r.nct_id]||"";
 $("pair").innerHTML="Pair "+(ps.indexOf(k)+1)+" of "+ps.length+": <a target=_blank rel=noopener href='https://clinicaltrials.gov/study/"+r.nct_id+"'>"+r.nct_id+"</a>"+(t?" &middot; "+esc(t):"");
 $("kind").textContent=r.kind.toUpperCase();$("kind").className="badge "+r.kind;
 $("rid").textContent=r.rule_id+(r.comment==="code rule"?" (from the trial's age or sex fields)":"");
 $("ctx").textContent=r.context||"";$("rule").textContent=r.rule;
 $("hint").textContent=r.kind==="exclusion"?"Exclusion rule: Applies (met) means this patient is OUT.":"Inclusion rule: Met means this patient satisfies it.";
 $("btns").innerHTML=NAMES[r.kind==="exclusion"?"exclusion":"inclusion"].map((b,j)=>"<button data-l='"+b[0]+"' class='"+(r.label===b[0]?"on":"")+"'><kbd>"+(j+1)+"</kbd><b class='"+b[0]+"'>"+b[1]+"</b><small>"+b[2]+"</small></button>").join("");
 document.querySelectorAll("#btns button").forEach(b=>b.onclick=()=>choose(b.dataset.l));
 S.quote=r.quote||"";S.pending=null;showQuote();$("msg").textContent="";$("comment").value=r.comment==="code rule"?"":(r.comment||"");
 const rows=S.rows.map((x,j)=>[x,j]).filter(([x])=>x.patient_id+" "+x.nct_id===k);
 $("list").innerHTML=rows.map(([x,j])=>"<div data-j='"+j+"' class='"+(j===S.i?"cur":"")+"'><span class='d "+(x.label||"none")+"'>"+(x.label?SHORT[x.label]:"&middot; to do")+"</span><span>"+esc((x.kind==="exclusion"?"[exc] ":"[inc] ")+x.rule)+"</span></div>").join("");
 document.querySelectorAll("#list div").forEach(d=>d.onclick=()=>{S.i=+d.dataset.j;show()});
 const cur=document.querySelector("#list .cur");if(cur)cur.scrollIntoView({block:"nearest"});progress()}
function showQuote(){const q=$("quote");if(S.quote){q.textContent="\u201c"+S.quote+"\u201d";q.className=""}else{q.textContent=S.pending?"Now select the words in the note that show it.":"No quote. Select words in the note (needed for met and not met).";q.className="empty"}}
async function save(label){const r=S.rows[S.i];const comment=$("comment").value.trim()||(r.comment==="code rule"?"code rule":"");
 const res=await fetch("/save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({index:S.i,label,quote:label==="met"||label==="not_met"?S.quote:"",comment})});
 const d=await res.json();if(!d.ok){$("msg").textContent="Not saved: "+d.error;return false}
 r.label=label;r.quote=label==="met"||label==="not_met"?S.quote:"";r.comment=comment;$("saved").textContent="Saved";setTimeout(()=>$("saved").textContent="",900);return true}
async function choose(label){if((label==="met"||label==="not_met")&&!S.quote){S.pending=label;showQuote();$("msg").textContent="Select the words in the note first (or press 3 for unknown).";return}
 if(await save(label))advance()}
function advance(){const n=S.rows.findIndex((r,j)=>j>S.i&&!r.label);S.i=n>=0?n:Math.min(S.i+1,S.rows.length-1);show()}
document.addEventListener("mouseup",e=>{if(!$("note").contains(e.target))return;const sel=window.getSelection();const t=norm(sel.toString());if(!t)return;
 S.quote=e.shiftKey&&S.quote?S.quote+" ... "+t:t;$("msg").textContent="";showQuote();$("note").innerHTML=highlight(S.notes[S.rows[S.i].patient_id],S.quote);
 if(S.pending){const l=S.pending;S.pending=null;save(l).then(ok=>ok&&advance())}});
document.addEventListener("keydown",e=>{if(e.target===$("comment")){if(e.key==="Enter"){save(S.rows[S.i].label||"").then(()=>$("comment").blur())}if(e.key==="Escape")$("comment").blur();return}
 if(e.metaKey||e.ctrlKey||e.altKey)return;const r=S.rows[S.i];const opts=NAMES[r.kind==="exclusion"?"exclusion":"inclusion"];
 if(["1","2","3","4"].includes(e.key)){choose(opts[+e.key-1][0]);e.preventDefault()}
 else if(e.key==="ArrowRight"||e.key==="j"){S.i=Math.min(S.i+1,S.rows.length-1);show()}
 else if(e.key==="ArrowLeft"||e.key==="k"){S.i=Math.max(S.i-1,0);show()}
 else if(e.key==="n"){advance()}
 else if(e.key==="c"){$("comment").focus();e.preventDefault()}
 else if(e.key==="Escape"){S.quote="";S.pending=null;showQuote();$("note").innerHTML=highlight(S.notes[r.patient_id],"")}});
$("prev").onclick=()=>{S.i=Math.max(S.i-1,0);show()};$("next").onclick=()=>{S.i=Math.min(S.i+1,S.rows.length-1);show()};$("todo").onclick=advance;
load();
</script></body></html>
"""
