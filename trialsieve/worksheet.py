"""The one-page screening worksheet a coordinator reads (Markdown)."""
from __future__ import annotations

from .schema import Effect, Group, Kind, TrialScreen, effect

_TITLES = {
    Group.LIKELY_ELIGIBLE: "Likely eligible",
    Group.NEEDS_INFO: "Needs information",
    Group.EXCLUDED: "Excluded",
}


def render(patient_label: str, screens: list[TrialScreen], judge_name: str, max_rules: int = 8,
           max_trials: int = 10) -> str:
    out = [
        f"# Screening worksheet (draft): {patient_label}",
        "",
        "Draft for research staff only. Check every item in the chart before contacting anyone.",
        f"Judge: {judge_name}{' (no model call: every rule from the trial text stays open)' if judge_name == 'mock' else ''}. "
        "Rules marked (code) come from the trial's own age and sex fields.",
        "",
    ]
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
            out.append("")
            if group == Group.EXCLUDED:
                rules = {r.id: r for r in s.rules}
                for v in s.verdicts:
                    r = rules[v.rule_id]
                    if effect(r.kind, v.label) == Effect.FAILS:
                        tag = " (code)" if r.source == "code" else ""
                        quote = f' Note says: "{v.quote}".' if v.quote else ""
                        reason = "" if r.source == "code" else f" {v.reason}"
                        out.append(f"- Out because: {r.display()}{tag}.{quote}{reason}".rstrip())
            else:
                rules = {r.id: r for r in s.rules}
                met = [(rules[v.rule_id], v) for v in s.verdicts if effect(rules[v.rule_id].kind, v.label) == Effect.PASSES
                       and v.quote]
                for r, v in met[:max_rules]:
                    tag = " (code)" if r.source == "code" else ""
                    out.append(f"- OK: {r.display()}{tag}. Note says: \"{v.quote}\".")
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
