"""Write reports/eval.md (tables) and reports/failures.md (the worst mistakes and why)."""

import pandas as pd

from resolver.config import load_config, repo_path
from resolver.tickets import load_tickets

MODE_ORDER = ["rules", "tfidf_logreg", "agent_local", "agent"]
HEADLINE = [
    "action_accuracy",
    "decision_accuracy",
    "auto_resolve_coverage",
    "auto_resolve_precision",
    "auto_decision_precision",
    "route_macro_f1",
    "misroute_rate",
    "escalation_recall",
    "unsafe_auto_reply_rate",
    "grounding_error_rate",
    "latency_median_s",
    "latency_p95_s",
    "cost_usd_per_1000_tickets",
    "fallback_rate",
    "threshold",
]


def fmt(value) -> str:
    """Show numbers with up to 3 decimals and n/a for missing values."""
    if value is None:
        return "n/a"
    return f"{value:.3f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def table(rows: list[list[str]]) -> str:
    """Build a markdown table; the first row is the header."""
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(lines)


SAMPLE_REASON = {
    "agent": "to stay within the free daily model quota",
    "agent_local": "because the local model answers slowly on a laptop",
}


def threshold_note(mode: str, kpis: dict) -> str:
    """Say how many dev tickets picked this mode's threshold, and why if it was not all of them."""
    used, total = kpis.get("dev_tickets_used"), len(load_tickets("dev"))
    if used is None or used >= total:
        return f"- {mode}: threshold {kpis['threshold']} picked on all {total} dev tickets."
    return (
        f"- {mode}: threshold {kpis['threshold']} picked on a fixed random sample of {used} of the {total} dev "
        f"tickets (seed {load_config()['seed']}), {SAMPLE_REASON.get(mode, 'to save model calls')}."
    )


def eval_markdown(report: dict) -> str:
    """Turn eval.json into readable tables: headline KPIs, the lookup split, confusion tables."""
    modes = [m for m in MODE_ORDER if m in report["modes"]]
    cfg = load_config()["model"]
    out = [
        f"# Evaluation on {report['test_tickets']} held-out test tickets",
        f"Evaluated on {report['evaluated_on']}. Thresholds picked on dev tickets only "
        f"(target precision {report['target_precision']}).",
        *[threshold_note(m, report["modes"][m]) for m in modes if report["modes"][m].get("threshold") is not None],
        f"Cost estimate uses the list price of the hosted model from {cfg['price_source']} "
        f"(checked {cfg['price_checked_on']}); the free tier itself cost nothing.",
        "",
        "## Headline KPIs",
        "auto_resolve_precision = full precision (decision + grounded reply: right action and every key fact in the "
        "reply); auto_decision_precision = decision-only precision (right action, reply not checked).",
        "",
    ]
    out.append(table([["KPI", *modes]] + [[k, *[fmt(report["modes"][m].get(k)) for m in modes]] for k in HEADLINE]))
    out += ["", "## Needs a lookup vs text is enough"]
    rows = [
        [
            "mode",
            "group",
            "tickets",
            "decision_accuracy",
            "auto_resolve_coverage",
            "auto_resolve_precision",
            "auto_decision_precision",
        ]
    ]
    for m in modes:
        for group, k in report["modes"][m]["by_group"].items():
            rows.append(
                [
                    m,
                    group,
                    str(k["tickets"]),
                    fmt(k["decision_accuracy"]),
                    fmt(k["auto_resolve_coverage"]),
                    fmt(k["auto_resolve_precision"]),
                    fmt(k.get("auto_decision_precision")),
                ]
            )
    out.append(table(rows))
    for m in modes:
        conf = report["modes"][m]["confusion"]
        out += ["", f"## Confusion table: {m} (rows = true action, columns = proposed)"]
        out.append(table([["true \\ proposed", *conf]] + [[t, *[str(v) for v in conf[t].values()]] for t in conf]))
    return "\n".join(out) + "\n"


def severity(row: pd.Series) -> tuple[float, str]:
    """Rank a mistake: unsafe auto-reply is worst, a missed automation is mildest."""
    if row["action"] == "AUTO_RESOLVE" and row["true_action"] == "ESCALATE":
        return 4, "auto-reply on a ticket that must reach a person"
    if row["action"] == "AUTO_RESOLVE" and not row["fully_ok"]:
        return 3, "wrong auto-reply (wrong action or missing facts)"
    if row["true_action"] == "ESCALATE" and row["action"] != "ESCALATE":
        return 2, "missed escalation"
    if row["action"] == "ROUTE" and not row["decision_ok"]:
        wanted = row["true_team"] if isinstance(row["true_team"], str) else row["true_action"]
        return 1, f"routed to {row['team']} instead of {wanted}"
    if row["true_action"] == "AUTO_RESOLVE" and row["action"] != "AUTO_RESOLVE":
        return 0.5, "could have been auto-resolved"
    return 0, ""


def failures_markdown(test_rows: dict[str, pd.DataFrame]) -> str:
    """List the 10 worst failures per mode with the reason and what the pipeline saw."""
    out = [
        "# Worst failures on the test set",
        "Ranked: unsafe auto-reply > wrong auto-reply > missed escalation > misroute > missed automation.",
    ]
    for mode in [m for m in MODE_ORDER if m in test_rows]:
        rows = test_rows[mode].copy()
        ranked = rows.apply(severity, axis=1, result_type="expand")
        rows["severity"], rows["reason"] = ranked[0], ranked[1]
        worst = rows[rows["severity"] > 0].sort_values(["severity", "ticket_id"], ascending=[False, True]).head(10)
        out += ["", f"## {mode} ({int((rows['severity'] > 0).sum())} tickets not fully right)"]
        for _, r in worst.iterrows():
            out.append(
                f"- **{r['ticket_id']}**: {r['reason']}. True intent `{r['true_intent']}`, understood as "
                f"`{r['intent']}`; proposed {r['action']} {r['team'] if isinstance(r['team'], str) else ''}. "
                f"Tools: {r['tools'] or 'none'}. "
                f"Guardrails: {r['notes'] or 'none'}."
                + (f" Fallback: {r['fallback_reason']}." if r["fallback"] else "")
            )
    return "\n".join(out) + "\n"


def write_reports(report: dict, test_rows: dict[str, pd.DataFrame]) -> None:
    """Save eval.md, failures.md and the per-ticket rows (local only, in reports/raw/)."""
    reports = repo_path(load_config()["paths"]["reports"])
    raw = reports / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for mode, rows in test_rows.items():
        rows.to_parquet(raw / f"{mode}_test.parquet", index=False)
    # Modes evaluated in an earlier run keep their rows, so failures.md always covers every mode.
    all_rows = {p.stem.replace("_test", ""): pd.read_parquet(p) for p in raw.glob("*_test.parquet")}
    (reports / "eval.md").write_text(eval_markdown(report), encoding="utf-8")
    (reports / "failures.md").write_text(failures_markdown(all_rows), encoding="utf-8")
