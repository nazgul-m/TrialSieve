"""The one-page screening worksheet a coordinator reads (Markdown).

It starts with the next step: for each likely-eligible trial, the nearest recruiting site,
how far it is, whom to contact and what to confirm; for each needs-information trial, the
first rules to check in the chart. The three groups with their evidence follow.
"""
from __future__ import annotations

import re

from .schema import Effect, Group, Kind, TrialScreen, effect

_TITLES = {
    Group.LIKELY_ELIGIBLE: "Likely eligible",
    Group.NEEDS_INFO: "Needs information",
    Group.EXCLUDED: "Excluded",
}
CHECK_FIRST = 3  # rules to check in the chart first, for a needs-information trial


_NOT_A_NAME = re.compile(r"https?://|www\.|@|study id", re.I)


def contact_name(c: dict) -> str:
    """The contact's name as a person reads it, or "" when ClinicalTrials.gov's name field holds a
    note instead (Dec 9: Roche's central contact is "Reference Study ID Number: WO46069
    https://forpatients.roche.com/ No attachments to email below.")."""
    name = " ".join(str(c.get("name") or "").split())
    return "" if len(name) > 60 or _NOT_A_NAME.search(name) else name


def contact_text(contacts: list[dict]) -> str:
    """"Jane Doe (contact), 212-555-0100 ext 2, jane@site.org; ..." with the study's central contact marked."""
    parts = []
    for c in contacts or []:
        bits = [contact_name(c) or ("Study contact" if c.get("central") else "Site contact")]
        role = (c.get("role") or "").replace("_", " ").lower()
        tags = [t for t in (role, "the study's central contact" if c.get("central") else "") if t]
        if tags:
            bits[0] += f" ({', '.join(tags)})"
        if c.get("phone"):
            bits.append(c["phone"] + (f" ext {c['phone_ext']}" if c.get("phone_ext") else ""))
        if c.get("email"):
            bits.append(c["email"])
        parts.append(", ".join(bits))
    return "; ".join(parts) if parts else "none listed"


def site_text(site: dict | None) -> str:
    """"Facility, City, ST 11215 (4 miles, recruiting)"; "" when the screen kept no site details."""
    if not site:
        return ""
    place = ", ".join(p for p in (site.get("facility"), site.get("city"), site.get("state")) if p)
    if site.get("zip"):
        place += f" {site['zip']}"
    status = (site.get("status") or "").replace("_", " ").lower() or "site status not listed"
    return f"{place} ({site.get('miles', 0):.0f} miles, {status})"


def next_steps(screens: list[TrialScreen], sites: dict | None = None, most_info: int = 5) -> list[str]:
    """The worksheet's action part, one block per trial to act on (Markdown lines)."""
    sites = sites or {}
    likely = [s for s in screens if s.group == Group.LIKELY_ELIGIBLE]
    info = [s for s in screens if s.group == Group.NEEDS_INFO]
    out = []
    if likely:
        out.append("Contact these sites about a referral (check the chart first):")
        out.append("")
        for i, s in enumerate(likely, 1):
            site = sites.get(s.nct_id)
            out.append(f"{i}. {s.nct_id}: {s.title}")
            if site:
                out.append(f"   Nearest recruiting site: {site_text(site)}")
                out.append(f"   Contact: {contact_text(site.get('contacts'))}")
            confirm = "; ".join(s.to_check[:CHECK_FIRST]) if s.to_check else "nothing left open on the list"
            more = f" (and {len(s.to_check) - CHECK_FIRST} more)" if len(s.to_check) > CHECK_FIRST else ""
            how = ("email or call the site contact about a referral" if site else
                   f"find the nearest recruiting site on https://clinicaltrials.gov/study/{s.nct_id} and ask about "
                   f"a referral")
            out.append(f"   Next step: {how}. Confirm: {confirm}{more}.")
        out.append("")
    else:
        out.append("No trial is likely eligible yet. Start with the needs-information trials: check the "
                   "rules below in the chart, then contact the site.")
        out.append("")
    if info:
        out.append("Needs information: check these in the chart first.")
        out.append("")
        for s in info[:most_info]:
            site = sites.get(s.nct_id)
            out.append(f"- {s.nct_id}: {s.title}")
            for text in s.to_check[:CHECK_FIRST]:
                out.append(f"  - [ ] {text}")
            if len(s.to_check) > CHECK_FIRST:
                out.append(f"  - ... and {len(s.to_check) - CHECK_FIRST} more (below)")
            if site:
                out.append(f"  Then contact: {contact_text(site.get('contacts'))}. Site: {site_text(site)}")
        if len(info) > most_info:
            out.append(f"- ... and {len(info) - most_info} more needs-information trials below.")
        out.append("")
    return out


def render(patient_label: str, screens: list[TrialScreen], judge_name: str, max_rules: int = 8,
           max_trials: int = 10, sites: dict | None = None, patient: str = "") -> str:
    """`sites`: nct_id -> the chosen site (search.Candidate.details). `patient`: the sentence
    saying which age and sex the code rules used and where they came from."""
    sites = sites or {}
    out = [
        f"# Screening worksheet (draft): {patient_label}",
        "",
        "Draft for research staff only. Check every item in the chart before contacting anyone.",
        f"Judge: {judge_name}{' (no model call: every rule from the trial text stays open)' if judge_name == 'mock' else ''}. "
        "Rules marked (code) come from the trial's own age and sex fields.",
    ]
    if patient:
        out.append(f"Age and sex used by the code rules: {patient}")
    out.append("")
    if screens:
        out.append("## Next step")
        out.append("")
        out += next_steps(screens, sites)
    for group in (Group.LIKELY_ELIGIBLE, Group.NEEDS_INFO, Group.EXCLUDED):
        items = [s for s in screens if s.group == group]
        out.append(f"## {_TITLES[group]} ({len(items)})")
        out.append("")
        if not items:
            out.append("None.")
            out.append("")
            continue
        for s in items[:max_trials]:
            out.append(f"### {s.nct_id}: {s.title}")
            out.append(f"https://clinicaltrials.gov/study/{s.nct_id}")
            site = sites.get(s.nct_id)
            if site and group != Group.EXCLUDED:
                out.append(f"Site: {site_text(site)}. Contact: {contact_text(site.get('contacts'))}.")
            out.append("")
            if group == Group.EXCLUDED:
                rules = {r.id: r for r in s.rules}
                for v in s.verdicts:
                    r = rules[v.rule_id]
                    if effect(r.kind, v.label) == Effect.FAILS:
                        tag = " (code)" if r.source == "code" else ""
                        quote = f' Note says: "{v.quote}".' if v.quote else ""
                        reason = f" {v.reason}" if r.source != "code" or not v.quote else ""
                        out.append(f"- Out because: {r.display()}{tag}.{quote}{reason}".rstrip())
            else:
                rules = {r.id: r for r in s.rules}
                met = [(rules[v.rule_id], v) for v in s.verdicts if effect(rules[v.rule_id].kind, v.label) == Effect.PASSES
                       and (v.quote or (rules[v.rule_id].source == "code" and v.rule_id != "code-status"))]
                for r, v in met[:max_rules]:
                    tag = " (code)" if r.source == "code" else ""
                    said = f" Note says: \"{v.quote}\"." if v.quote else f" {v.reason}"
                    out.append(f"- OK: {r.display()}{tag}.{said}")
                if s.to_check:
                    out.append(f"- To check in the chart ({len(s.to_check)}):")
                    for text in s.to_check[:max_rules]:
                        out.append(f"  - [ ] {text}")
                    if len(s.to_check) > max_rules:
                        out.append(f"  - ... and {len(s.to_check) - max_rules} more")
            out.append("")
        if len(items) > max_trials:
            out.append(f"... and {len(items) - max_trials} more in this group.")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def summary_line(screens: list[TrialScreen]) -> str:
    counts = {g: sum(1 for s in screens if s.group == g) for g in Group}
    inc = sum(1 for s in screens for r in s.rules if r.kind == Kind.INCLUSION)
    return (f"{counts[Group.LIKELY_ELIGIBLE]} likely eligible, {counts[Group.NEEDS_INFO]} need information, "
            f"{counts[Group.EXCLUDED]} excluded ({inc} inclusion rules in total)")
