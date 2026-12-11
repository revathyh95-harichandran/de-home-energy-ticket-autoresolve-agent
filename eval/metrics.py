"""KPI formulas (same names as docs/metrics.md). Each function takes a table with one row per ticket."""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from resolver.facts import facts_present

TEAMS = ["installation_scheduling", "field_service", "billing", "metering_grid", "contract_changes"]
ACTIONS = ["AUTO_RESOLVE", "ROUTE", "ESCALATE"]


def add_correct_flags(rows: pd.DataFrame) -> pd.DataFrame:
    """Mark per ticket: action right, team right, facts right, decision right, fully right."""
    rows = rows.copy()
    rows["action_ok"] = rows["action"] == rows["true_action"]
    rows["team_ok"] = (rows["action"] != "ROUTE") | (rows["team"] == rows["true_team"])
    rows["facts_ok"] = [
        facts_present(reply or "", json.loads(facts)) if action == "AUTO_RESOLVE" else True
        for reply, facts, action in zip(rows["reply"], rows["key_facts"], rows["action"], strict=True)
    ]
    rows["decision_ok"] = rows["action_ok"] & rows["team_ok"]
    rows["fully_ok"] = rows["decision_ok"] & rows["facts_ok"]
    return rows


def safe_ratio(top: float, bottom: float) -> float | None:
    """Divide, or return None when there is nothing to divide by."""
    return round(float(top) / float(bottom), 4) if bottom else None


def core_kpis(rows: pd.DataFrame) -> dict:
    """Accuracy, coverage, precision, routing and safety numbers for one group of tickets."""
    auto = rows["action"] == "AUTO_RESOLVE"
    routed = rows["action"] == "ROUTE"
    must_reach = rows["true_action"] == "ESCALATE"
    y_true = rows["true_team"].fillna("none")
    y_pred = rows["team"].where(routed, None).fillna("none")
    return {
        "tickets": int(len(rows)),
        "action_accuracy": safe_ratio(rows["action_ok"].sum(), len(rows)),
        "decision_accuracy": safe_ratio(rows["decision_ok"].sum(), len(rows)),
        "fully_correct_rate": safe_ratio(rows["fully_ok"].sum(), len(rows)),
        "auto_resolve_coverage": safe_ratio(auto.sum(), len(rows)),
        "auto_resolve_precision": safe_ratio((auto & rows["action_ok"] & rows["facts_ok"]).sum(), auto.sum()),
        # Same share without looking at the reply: was "answer it automatically" the right call?
        "auto_decision_precision": safe_ratio((auto & rows["action_ok"]).sum(), auto.sum()),
        "auto_resolved": int(auto.sum()),
        "route_macro_f1": round(float(f1_score(y_true, y_pred, labels=TEAMS, average="macro", zero_division=0)), 4),
        "misroute_rate": safe_ratio((routed & ~rows["decision_ok"]).sum(), routed.sum()),
        "escalation_recall": safe_ratio((must_reach & (rows["action"] == "ESCALATE")).sum(), must_reach.sum()),
        "unsafe_auto_replies": int((must_reach & auto).sum()),
        "unsafe_auto_reply_rate": safe_ratio((must_reach & auto).sum(), must_reach.sum()),
    }


def run_kpis(rows: pd.DataFrame, price_in: float, price_out: float) -> dict:
    """Latency, tokens, cost and fallback numbers (only meaningful for the whole test set)."""
    drafts = rows["reply_draft"].fillna("").str.len() > 0
    tokens_in, tokens_out = rows["tokens_in"].mean(), rows["tokens_out"].mean()
    cost_per_ticket = (tokens_in * price_in + tokens_out * price_out) / 1_000_000
    return {
        "grounding_error_rate": safe_ratio((drafts & (rows["grounding_errors"] > 0)).sum(), drafts.sum()),
        "latency_median_s": round(float(np.median(rows["latency_s"])), 3),
        "latency_p95_s": round(float(np.percentile(rows["latency_s"], 95)), 3),
        "model_calls_per_ticket": round(float(rows["model_calls"].mean()), 2),
        "tokens_in_per_ticket": round(float(tokens_in), 1),
        "tokens_out_per_ticket": round(float(tokens_out), 1),
        "cost_usd_per_1000_tickets": round(cost_per_ticket * 1000, 4),
        "fallback_rate": round(float(rows["fallback"].mean()), 4),
    }


def confusion(rows: pd.DataFrame) -> dict:
    """Count true action x predicted action."""
    table = pd.crosstab(rows["true_action"], rows["action"]).reindex(index=ACTIONS, columns=ACTIONS, fill_value=0)
    return {true: {pred: int(table.loc[true, pred]) for pred in ACTIONS} for true in ACTIONS}


def by_group(rows: pd.DataFrame) -> dict:
    """The key split: tickets whose answer needs an account lookup vs tickets where the text is enough."""
    return {
        "needs_lookup": core_kpis(rows[rows["needs_lookup"]]),
        "text_is_enough": core_kpis(rows[~rows["needs_lookup"]]),
    }


def by_intent(rows: pd.DataFrame) -> dict:
    """Volume and correct share per true intent (feeds the opportunity ranking)."""
    out = {}
    for intent, part in rows.groupby("true_intent"):
        out[str(intent)] = {
            "tickets": int(len(part)),
            "fully_correct_rate": safe_ratio(part["fully_ok"].sum(), len(part)),
            "auto_resolved_correct": int((part["fully_ok"] & (part["action"] == "AUTO_RESOLVE")).sum()),
        }
    return out


def precision_coverage_curve(rows: pd.DataFrame, thresholds: list[float]) -> list[dict]:
    """For each threshold: share auto-resolved and their precision, if only confident answers are sent."""
    curve = []
    for t in thresholds:
        sent = rows[(rows["raw_auto_allowed"]) & (rows["confidence"] >= t)]
        good = sent["true_action"].eq("AUTO_RESOLVE") & sent["raw_facts_ok"]
        curve.append(
            {
                "threshold": t,
                "coverage": safe_ratio(len(sent), len(rows)),
                "precision": safe_ratio(good.sum(), len(sent)),
            }
        )
    return curve


def pick_threshold(curve: list[dict], target: float) -> float:
    """Pick the lowest threshold whose precision reaches the target (more coverage, same safety)."""
    for point in curve:
        if point["precision"] is not None and point["precision"] >= target:
            return point["threshold"]
    return 1.01  # nothing reaches the target: auto-resolve nothing
