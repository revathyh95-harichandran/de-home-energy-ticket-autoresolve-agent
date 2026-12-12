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


def compare(a_name: str, a, b_name: str, b, show=None) -> str:
    """Say which of two values is higher, in words (shown as percent unless `show` is given)."""
    show = show or pct
    if a is None or b is None or round(a, 2) == round(b, 2):
        return f"{a_name} and {b_name} are level ({show(a)} vs {show(b)})"
    winner, loser = ((a_name, a), (b_name, b)) if a > b else ((b_name, b), (a_name, a))
    return f"{winner[0]} beats {loser[0]} ({show(winner[1])} vs {show(loser[1])})"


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


def dev_precision_at(m: dict):
    """Full precision on the dev tickets at the threshold that was picked."""
    point = next((p for p in m.get("curve_dev", []) if p["threshold"] == m["threshold"]), None)
    return point["precision"] if point else None


def subject(mode: str) -> str:
    """Name of a mode at the start of a sentence."""
    name = "rules mode" if mode == "rules" else NAMES[mode]
    return name[0].upper() + name[1:]


def headline(s: dict) -> str:
    """Headline for the 60-second box: auto-resolve at the chosen threshold, then every mode by ticket type."""
    main = main_mode(s)
    m = s["modes"][main]
    used, total = m.get("dev_tickets_used"), s["facts"]["dev_tickets"]
    sample = f"picked on all {total} dev tickets"
    if used and used < total:
        sample = f"picked on a fixed random {used} of the {total} dev tickets"
    if m["auto_resolve_coverage"]:
        auto = (
            f"{subject(main)} auto-resolves {pct(m['auto_resolve_coverage'])} of tickets "
            f"at {pct(m['auto_resolve_precision'])} full precision (decision + grounded reply), "
            f"threshold {m['threshold']} {sample}."
        )
        dev_precision = dev_precision_at(m)
        target = s["eval"]["target_precision"]
        if m["auto_resolve_precision"] is not None and m["auto_resolve_precision"] < target:
            auto += (
                f" That is below the {pct(target)} target: on the dev sample this threshold reached "
                f"{pct(dev_precision)}, so the small dev sample was too optimistic."
            )
    else:
        auto = (
            f"{subject(main)} auto-resolves nothing: no confidence threshold reached the "
            f"{pct(s['eval']['target_precision'])} full-precision target ({sample}), "
            "so everything is routed or escalated."
        )
    order = [mode for mode in ("agent", "agent_local", "tfidf_logreg", "rules") if mode in s["modes"]]
    table = ["> | Right action and team | Needs a lookup | Text is enough |", "> |---|---|---|"]
    for mode in order:
        table.append(
            f"> | {NAMES[mode].removeprefix('the ')} | {pct(group_acc(s, mode, 'needs_lookup'))} | "
            f"{pct(group_acc(s, mode, 'text_is_enough'))} |"
        )
    return "\n".join(
        [
            f"> 1. {auto}",
            f"> 2. Escalation recall {pct(m['escalation_recall'])}, {m['unsafe_auto_replies']} unsafe auto-replies.",
            "> 3. Right action and team on the same tickets, split by whether the answer needs account data:",
            ">",
            *table,
            ">",
            f"> Cost: {m['cost_usd_per_1000_tickets']:.2f} USD per 1,000 tickets at list price; median "
            f"{m['latency_median_s']:.2f} s per ticket.",
        ]
    )


def key_finding(s: dict) -> str:
    """The lookup vs text-only finding, worded from the numbers."""
    main = main_mode(s)
    lookup = f"On tickets that need account data, {versus_rules(s, main, 'needs_lookup')}"
    if "tfidf_logreg" in s["modes"] and main not in ("rules", "tfidf_logreg"):
        agent_acc = group_acc(s, main, "needs_lookup")
        text_acc = group_acc(s, "tfidf_logreg", "needs_lookup")
        lookup += f", and {compare(NAMES[main], agent_acc, 'text-only ML', text_acc)}"
    lines = [
        f"**Key finding.** {lookup}. On tickets where the text is enough, {versus_rules(s, main, 'text_is_enough')}."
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
            show = (lambda v: "n/a" if v is None else f"{v:.2f}") if key == "route_macro_f1" else None
            out.append(f"- {label[0].upper() + label[1:]}: {compare(NAMES[main], m[key], NAMES[other], o[key], show)}.")
    out.append(
        f"- Grounding: {pct(m['grounding_error_rate'])} of the reply drafts from {NAMES[main]} had a number or date "
        "not found in the lookups; the grounding guardrail turned those into routed drafts instead of replies."
    )
    out.append(f"- Fallback: {pct(m['fallback_rate'])} of tickets fell back to rules (timeout, error or invalid JSON).")
    target = s["eval"]["target_precision"]
    if m["auto_resolve_precision"] is not None and m["auto_resolve_precision"] < target:
        out.append(
            f"- Weak spot: full precision on test is {pct(m['auto_resolve_precision'])}, below the {pct(target)} "
            f"target, although the threshold reached {pct(dev_precision_at(m))} on "
            f"{m['dev_tickets_used']} dev tickets. "
            "A larger dev sample or a stricter threshold would be needed before switching auto-replies on."
        )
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


def threshold_limits(s: dict) -> str:
    """One bullet per model mode whose threshold was picked on fewer than all dev tickets."""
    reasons = {
        "agent": "to stay within the free daily model quota",
        "agent_local": "the local model is slow on a laptop",
    }
    total = s["facts"]["dev_tickets"]
    lines = [
        f"- The {NAMES[m].removeprefix('the ')} threshold was picked on a fixed random {k['dev_tickets_used']} of the "
        f"{total} dev tickets ({reasons[m]}), not all of them, so the threshold is less certain."
        for m, k in s["modes"].items()
        if m in reasons and k.get("dev_tickets_used", total) < total
    ]
    return "\n".join(lines)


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
