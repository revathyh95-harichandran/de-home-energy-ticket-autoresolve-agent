"""README text blocks whose wording depends on the results (which mode wins is computed, never typed)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = {
    "rules": "rules",
    "tfidf_logreg": "text-only ML",
    "agent_local": "the local-model agent",
    "agent": "the hosted-model agent",
}


def pct(value) -> str:
    """Share as a whole percent, or n/a."""
    return "n/a" if value is None else f"{value * 100:.0f} %"


def main_mode(s: dict) -> str:
    """The best model mode that was evaluated."""
    return next(m for m in ("agent", "agent_local", "rules") if m in s["modes"])


def group_acc(s: dict, mode: str, group: str):
    """Right action and team for one mode and one ticket group."""
    return s["modes"][mode]["by_group"][group]["decision_accuracy"]


def compare(a_name: str, a, b_name: str, b) -> str:
    """Say which of two shares is higher, in words."""
    if a is None or b is None or round(a, 2) == round(b, 2):
        return f"{a_name} and {b_name} are level ({pct(a)} vs {pct(b)})"
    winner, loser = ((a_name, a), (b_name, b)) if a > b else ((b_name, b), (a_name, a))
    return f"{winner[0]} beats {loser[0]} ({pct(winner[1])} vs {pct(loser[1])})"


def rival(s: dict, mode: str) -> str | None:
    """The mode to compare with: rules for a model mode, the text-only baseline for rules."""
    if mode != "rules":
        return "rules"
    return "tfidf_logreg" if "tfidf_logreg" in s["modes"] else None


def versus_rules(s: dict, mode: str, group: str) -> str:
    """Compare one mode with its rival on one ticket group, in words."""
    other = rival(s, mode)
    if other is None:
        return f"{NAMES[mode]} gets {pct(group_acc(s, mode, group))} right"
    return compare(NAMES[mode], group_acc(s, mode, group), NAMES[other], group_acc(s, other, group))


def headline(s: dict) -> str:
    """Three headline results for the 60-second box."""
    m = s["modes"][main_mode(s)]
    if m["auto_resolve_coverage"]:
        auto = (
            f"Auto-resolves {pct(m['auto_resolve_coverage'])} of tickets at {pct(m['auto_resolve_precision'])} "
            f"precision (threshold {m['threshold']} picked on dev tickets)."
        )
    else:
        auto = (
            f"Auto-resolves nothing: no confidence threshold reached the {pct(s['eval']['target_precision'])} "
            "precision target on dev tickets, so everything is routed or escalated."
        )
    lookup = f"On tickets that need a lookup, {versus_rules(s, main_mode(s), 'needs_lookup')} on right action and team"
    if "tfidf_logreg" in s["modes"] and rival(s, main_mode(s)) != "tfidf_logreg":
        lookup += f"; text-only ML reaches {pct(group_acc(s, 'tfidf_logreg', 'needs_lookup'))}"
    return "\n".join(
        [
            f"> 1. {auto}",
            f"> 2. Escalation recall {pct(m['escalation_recall'])}, {m['unsafe_auto_replies']} unsafe auto-replies.",
            f"> 3. {lookup}.",
            f"> Cost: {m['cost_usd_per_1000_tickets']:.2f} USD per 1,000 tickets at list price; median "
            f"{m['latency_median_s']:.2f} s per ticket.",
        ]
    )


def key_finding(s: dict) -> str:
    """The lookup vs text-only finding, worded from the numbers."""
    main = main_mode(s)
    lines = [
        "**Key finding.** "
        f"On tickets that need account data, {versus_rules(s, main, 'needs_lookup')}. "
        f"On tickets where the text is enough, {versus_rules(s, main, 'text_is_enough')}."
    ]
    if "tfidf_logreg" in s["modes"]:
        lines.append(
            "Text-only ML, which never looks at account data, gets "
            f"{pct(group_acc(s, 'tfidf_logreg', 'needs_lookup'))} "
            f"of the lookup tickets right and {pct(group_acc(s, 'tfidf_logreg', 'text_is_enough'))} of the others: "
            "the right answer to 'my battery shows 0 %' is not in the text."
        )
    return " ".join(lines)


def evaluation_text(s: dict) -> str:
    """Where each mode is strong or weak, including where rules win."""
    main, out = main_mode(s), []
    m, r = s["modes"][main], s["modes"]["rules"]
    other = rival(s, main)
    if other is not None:
        o = s["modes"][other]
        for key, label in (
            ("auto_resolve_coverage", "auto-resolve coverage"),
            ("route_macro_f1", "routing macro-F1"),
            ("escalation_recall", "escalation recall"),
        ):
            out.append(f"- {label[0].upper() + label[1:]}: {compare(NAMES[main], m[key], NAMES[other], o[key])}.")
    out.append(
        f"- Grounding: {pct(m['grounding_error_rate'])} of the reply drafts from {NAMES[main]} had a number or date "
        "not found in the lookups; the grounding guardrail turned those into routed drafts instead of replies."
    )
    out.append(f"- Fallback: {pct(m['fallback_rate'])} of tickets fell back to rules (timeout, error or invalid JSON).")
    if r["auto_resolve_coverage"] == 0:
        out.append(
            f"- Rules auto-resolve nothing: on dev tickets their best precision stayed below the "
            f"{pct(s['eval']['target_precision'])} target, mostly because a keyword such as 'battery' also appears in "
            "warranty or offer questions."
        )
    if s.get("eval_ci"):
        ci = s["eval_ci"]["modes"].get(main, {})
        for key, label in (("auto_resolve_precision", "precision"), ("auto_resolve_coverage", "coverage")):
            if key in ci and ci[key]["low"] is not None:
                out.append(
                    f"- Bootstrap {pct(s['eval_ci']['confidence'])} interval for {label}: "
                    f"{pct(ci[key]['low'])} to {pct(ci[key]['high'])} ({s['eval_ci']['resamples']:,} resamples)."
                )
    return "\n".join(out)


def masking_left(s: dict) -> str:
    """How many personal values the masking test found after masking."""
    return str(s["masking"]["left_after_masking"])


def baseline_where(s: dict) -> str:
    """Point to the baseline, or say it is not built."""
    if "tfidf_logreg" in s["modes"]:
        return "`eval/baselines.py` (TF-IDF + logistic regression, text only)"
    return "not built yet (see What I'd build next)"


def stats_where(s: dict) -> str:
    """Point to the statistics work that exists."""
    if s.get("eval_ci"):
        return "`eval/bootstrap.py` (bootstrap confidence intervals), threshold choice on dev data"
    return "threshold choice on dev data with a precision vs coverage curve (`eval/metrics.py`)"


def business_where(s: dict) -> str:
    """Point to the queue replay if it exists."""
    return ", `eval/queue_replay.py` (queue replay)" if s.get("business_case") else ""


def next_steps(s: dict) -> str:
    """What is not built, listed only here and never described as done."""
    items = []
    if "tfidf_logreg" not in s["modes"]:
        items.append("A text-only ML baseline (TF-IDF + logistic regression) to show what the lookups add.")
    if not s.get("eval_ci"):
        items.append("Bootstrap confidence intervals for coverage, precision and escalation recall.")
    if not s.get("business_case"):
        items.append("A queue replay of the twelve weeks to estimate first-response time and hours saved.")
    if not (ROOT / "notebooks" / "walkthrough.ipynb").exists():
        items.append("A notebook that follows one ticket through every step.")
    if not (ROOT / ".github" / "workflows" / "ci.yml").exists():
        items.append("A CI workflow running lint, tests, dbt and the smoke eval on every push.")
    items += [
        "A Power BI page on the same marts (exported to Parquet).",
        "Connect to a real helpdesk API in shadow mode (proposals only, people still answer).",
        "A ticket volume forecast per intent.",
        "Serve the lookups as an MCP tool server.",
        "Tracing of every step, and a feedback loop that learns from rejected proposals.",
    ]
    return "\n".join(f"- {item}" for item in items)
