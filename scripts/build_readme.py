"""Render README.md from docs/README.template.md, filling every number from reports/*.json.

Run: python scripts/build_readme.py
Placeholders: {{source.path|format}} e.g. {{main.auto_resolve_precision|pct}}, and {{block:name}} for tables.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import readme_blocks  # noqa: E402

from resolver.config import load_config  # noqa: E402

REPORTS = ROOT / "reports"
MODE_NAME = {
    "rules": "Rules",
    "tfidf_logreg": "Text-only ML",
    "agent_local": "Agent (local model)",
    "agent": "Agent (hosted model)",
}
PLACEHOLDER = re.compile(r"\{\{([^}]+)\}\}")


def write_facts() -> dict:
    """Copy the settings the README mentions from config.yaml into reports/facts.json."""
    cfg = load_config()
    profile = json.loads((REPORTS / "data_profile.json").read_text(encoding="utf-8"))
    data, agent, assumptions = cfg["data"], cfg["agent"], cfg["assumptions"]
    facts = {
        "seed": cfg["seed"],
        "n_customers": data["n_customers"],
        "n_tickets": data["n_tickets"],
        "weeks": data["weeks"],
        "dev_weeks": data["dev_weeks"],
        "test_weeks": data["weeks"] - data["dev_weeks"],
        "dev_tickets": profile["tickets_dev"],
        "target_precision": agent["target_precision"],
        "max_tool_calls": agent["max_tool_calls"],
        "max_model_calls_per_ticket": 2,
        "timeout_s": cfg["model"]["timeout_s"],
        "smoke_tickets": agent["smoke_tickets"],
        "eur_per_agent_hour": assumptions["eur_per_agent_hour"],
        "help_articles": profile["rows"]["help_center"] // 2,
        "readme_read_seconds": 60,
        "cost_basis_tickets": 1000,
        "model_id": cfg["model"]["model_id"],
        "local_model_id": cfg["model_local"]["model_id"],
        "price_checked_on": cfg["model"]["price_checked_on"],
    }
    (REPORTS / "facts.json").write_text(json.dumps(facts, indent=1), encoding="utf-8")
    return facts


def load_sources() -> dict:
    """Load every JSON the README may quote, plus 'main' = the best model mode that was evaluated."""
    report = json.loads((REPORTS / "eval.json").read_text(encoding="utf-8"))
    modes = report["modes"]
    main = next(m for m in ("agent", "agent_local", "rules") if m in modes)
    sources = {
        "eval": report,
        "modes": modes,
        "main": modes[main],
        "rules": modes["rules"],
        "profile": json.loads((REPORTS / "data_profile.json").read_text(encoding="utf-8")),
        "facts": write_facts(),
        "main_name": MODE_NAME[main],
    }
    for optional in ("walkthrough_example", "business_case", "eval_ci", "masking"):
        path = REPORTS / f"{optional}.json"
        sources[optional] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return sources


def lookup(sources: dict, path: str):
    """Follow a dotted path like 'main.by_group.needs_lookup.decision_accuracy'."""
    value = sources
    for part in path.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def fmt(value, style: str) -> str:
    """Format a value: pct (52 %), pct1 (52.3 %), int (1,200), num (0.12), raw."""
    if value is None:
        return "n/a"
    if style == "pct":
        return f"{value * 100:.0f} %"
    if style == "pct1":
        return f"{value * 100:.1f} %"
    if style == "int":
        return f"{int(value):,}"
    if style == "num":
        return f"{value:.2f}"
    if style == "num3":
        return f"{value:.3f}"
    return str(value)


def results_table(sources: dict) -> str:
    """One row per KPI, one column per evaluated mode."""
    modes = [m for m in MODE_NAME if m in sources["modes"]]
    rows = [
        ("Right action and team", "decision_accuracy", "pct"),
        ("Auto-resolved (coverage)", "auto_resolve_coverage", "pct"),
        ("Full precision (decision + grounded reply)", "auto_resolve_precision", "pct"),
        ("Decision-only precision (reply not checked)", "auto_decision_precision", "pct"),
        ("Routing macro-F1", "route_macro_f1", "num"),
        ("Misroute rate", "misroute_rate", "pct"),
        ("Escalation recall", "escalation_recall", "pct"),
        ("Unsafe auto-replies", "unsafe_auto_replies", "int"),
        ("Grounding errors in drafts", "grounding_error_rate", "pct"),
        ("Fallback rate", "fallback_rate", "pct"),
        ("Median latency (s)", "latency_median_s", "num"),
        ("p95 latency (s)", "latency_p95_s", "num"),
        ("USD per 1,000 tickets (list price)", "cost_usd_per_1000_tickets", "num"),
    ]
    lines = ["| KPI | " + " | ".join(MODE_NAME[m] for m in modes) + " |", "|---" * (len(modes) + 1) + "|"]
    for label, key, style in rows:
        lines.append(f"| {label} | " + " | ".join(fmt(sources["modes"][m].get(key), style) for m in modes) + " |")
    return "\n".join(lines)


def lookup_split(sources: dict) -> str:
    """Right action and team per mode, for 'needs a lookup' vs 'text is enough'."""
    modes = [m for m in MODE_NAME if m in sources["modes"]]
    lines = ["| Mode | Needs a lookup | Text is enough |", "|---|---|---|"]
    for m in modes:
        groups = sources["modes"][m]["by_group"]
        lines.append(
            f"| {MODE_NAME[m]} | {fmt(groups['needs_lookup']['decision_accuracy'], 'pct')} | "
            f"{fmt(groups['text_is_enough']['decision_accuracy'], 'pct')} |"
        )
    return "\n".join(lines)


def journey(sources: dict) -> str:
    """Short version of the walkthrough ticket: masked text, lookups, reply, action."""
    walk = sources["walkthrough_example"]
    if not walk:
        return "_The walkthrough example is created by `scripts/walkthrough_example.py`._"
    tools = ", ".join(c["tool"] for c in walk["tool_calls"])
    return "\n".join(
        [
            f"Ticket {walk['ticket_id']}, {walk['mode']} mode:",
            "",
            "```text",
            walk["masked_text"],
            "```",
            "",
            f"- Masking replaced {walk['personal_values_masked']} personal values.",
            f"- Safety rule: {'hit' if walk['safety_hits'] else 'no hit'}. Intent: `{walk['intent']}`.",
            f"- Lookups: {tools}.",
            f'- Reply: "{walk["reply"]}"',
            f"- Action: {walk['final_action']} in {walk['latency_s']} s.",
        ]
    )


def render(template: str, sources: dict) -> str:
    """Replace every placeholder; an unknown placeholder stops the build."""
    blocks = {"results_table": results_table, "lookup_split": lookup_split, "journey": journey}
    for name in (
        "headline",
        "key_finding",
        "evaluation_text",
        "masking_left",
        "baseline_where",
        "stats_where",
        "business_where",
        "next_steps",
        "threshold_limits",
    ):
        blocks[name] = getattr(readme_blocks, name)

    def replace(match: re.Match) -> str:
        key = match.group(1).strip()
        if key.startswith("block:"):
            return blocks[key[6:]](sources)
        path, _, style = key.partition("|")
        return fmt(lookup(sources, path), style or "raw")

    return PLACEHOLDER.sub(replace, template)


def main() -> None:
    """Build README.md."""
    template = (ROOT / "docs" / "README.template.md").read_text(encoding="utf-8")
    (ROOT / "README.md").write_text(render(template, load_sources()), encoding="utf-8")
    print("wrote README.md")


if __name__ == "__main__":
    main()
