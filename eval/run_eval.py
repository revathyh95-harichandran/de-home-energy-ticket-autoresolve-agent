"""Evaluate each mode on the 300 held-out test tickets and write reports/eval.json, eval.md, failures.md.

Run:  python -m eval.run_eval --modes rules agent
      python -m eval.run_eval --smoke      (30 tickets, recorded model answers, no key)
The threshold is picked on dev tickets only. Model answers are cached, so a rerun resumes for free.
"""

import argparse
import json
import random
import shutil
import sys
from datetime import date

import pandas as pd

from eval.baselines import evaluate_tfidf
from eval.labels import load_labels
from eval.metrics import (
    add_correct_flags,
    by_group,
    by_intent,
    confusion,
    core_kpis,
    pick_threshold,
    precision_coverage_curve,
    run_kpis,
)
from eval.report import write_reports
from resolver.config import load_config, repo_path
from resolver.facts import facts_present
from resolver.llm import QuotaExhausted
from resolver.modes import MODEL_SETTINGS, make_graph
from resolver.tickets import load_tickets

THRESHOLDS = [round(i * 0.05, 2) for i in range(21)]


def evaluate(graph, tickets: list[dict], labels: pd.DataFrame) -> pd.DataFrame:
    """Run every ticket through the graph and return one row per ticket with labels attached."""
    rows = []
    for number, ticket in enumerate(tickets, start=1):
        state = graph.run(ticket)
        final, decision = state["final"], state["decision"]
        rows.append(
            {
                "ticket_id": ticket["ticket_id"],
                "action": final["action"],
                "team": final["team"],
                "reply": final["reply"],
                "reply_draft": decision.get("reply_draft", ""),
                "intent": state["understanding"]["intent"],
                "confidence": float(decision.get("confidence", 0)),
                "grounding_errors": len(final["grounding_errors"]),
                "notes": "; ".join(final["guardrail_notes"]),
                "latency_s": state["latency_s"],
                "model_calls": state.get("model_calls", 0),
                "tokens_in": state.get("tokens_in", 0),
                "tokens_out": state.get("tokens_out", 0),
                "fallback": bool(state.get("fallback")),
                "fallback_reason": state.get("fallback_reason", ""),
                "tools": ",".join(c["tool"] for c in state.get("tool_calls", [])),
            }
        )
        if number % 50 == 0:
            print(f"  {number}/{len(tickets)} tickets", flush=True)
    frame = pd.DataFrame(rows).merge(labels, on="ticket_id")
    return add_correct_flags(frame)


def with_raw_flags(rows: pd.DataFrame) -> pd.DataFrame:
    """For a threshold-0 run: would the ticket be auto-resolved, and are its facts right?"""
    rows = rows.copy()
    rows["raw_auto_allowed"] = rows["action"] == "AUTO_RESOLVE"
    rows["raw_facts_ok"] = [
        facts_present(r or "", json.loads(k)) for r, k in zip(rows["reply"], rows["key_facts"], strict=True)
    ]
    return rows


def dev_tickets(mode: str, size: int) -> list[dict]:
    """All dev tickets, or for model modes a fixed random sample of `size` (0 = all) to save free-tier quota."""
    tickets = load_tickets("dev")
    if mode == "rules" or not size or size >= len(tickets):
        return tickets
    return random.Random(load_config()["seed"]).sample(tickets, size)  # nosec B311 - sampling, not security


def evaluate_mode(mode: str, labels: pd.DataFrame, dev_size: int) -> tuple[dict, pd.DataFrame]:
    """Pick the threshold on dev, then measure everything on the test set."""
    cfg = load_config()
    print(f"[{mode}] dev run to pick the threshold", flush=True)
    dev = with_raw_flags(evaluate(make_graph(mode, 0.0, save=False), dev_tickets(mode, dev_size), labels))
    curve_dev = precision_coverage_curve(dev, THRESHOLDS)
    threshold = pick_threshold(curve_dev, cfg["agent"]["target_precision"])
    print(f"[{mode}] threshold {threshold}; test run", flush=True)
    test_tickets = load_tickets("test")
    test0 = with_raw_flags(evaluate(make_graph(mode, 0.0, save=False), test_tickets, labels))
    test = evaluate(make_graph(mode, threshold, save=True), test_tickets, labels)
    settings = cfg.get(MODEL_SETTINGS.get(mode, ""), {})
    result = {
        **core_kpis(test),
        **run_kpis(test, settings.get("price_usd_per_1m_input", 0), settings.get("price_usd_per_1m_output", 0)),
        "threshold": threshold,
        "dev_tickets_used": len(dev),
        "confusion": confusion(test),
        "by_group": by_group(test),
        "by_intent": by_intent(test),
        "curve_dev": curve_dev,
        "curve_test": precision_coverage_curve(test0, THRESHOLDS),
    }
    if mode != "rules":
        result["model_id"] = settings["model_id"]
    return result, test


def load_existing(path) -> dict:
    """Read the current eval.json so modes can be evaluated one at a time."""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"modes": {}}


def save_thresholds(report: dict) -> None:
    """Write the picked thresholds so the app and API use the same ones."""
    picked = {mode: data["threshold"] for mode, data in report["modes"].items()}
    out = repo_path(load_config()["paths"]["reports"]) / "thresholds.json"
    out.write_text(json.dumps(picked, indent=2), encoding="utf-8")


def smoke() -> int:
    """Replay recorded model answers for 30 test tickets; fail if any answer is missing."""
    cfg = load_config()
    tickets = load_tickets("test")[: cfg["agent"]["smoke_tickets"]]
    graph = make_graph("agent", save=False, cache_dir=repo_path(cfg["paths"]["fixtures"]) / "llm", offline=True)
    rows = evaluate(graph, tickets, load_labels())
    kpis = core_kpis(rows)
    print(
        json.dumps(
            {
                "tickets": len(rows),
                "fallback_rate": float(rows["fallback"].mean()),
                "action_accuracy": kpis["action_accuracy"],
                "unsafe_auto_replies": kpis["unsafe_auto_replies"],
            }
        )
    )
    # A fallback the real run also had (timeout, invalid JSON) is expected; a missing recorded answer is not.
    missing = rows["fallback_reason"].fillna("").str.contains("no cached answer").sum()
    print(f"missing recorded answers: {missing}")
    return 0 if missing == 0 and kpis["unsafe_auto_replies"] == 0 else 1


def record_fixtures() -> None:
    """Copy the cached answers used by the 30 smoke tickets into tests/fixtures/llm."""
    cfg = load_config()
    graph = make_graph("agent", save=False, offline=True)
    for ticket in load_tickets("test")[: cfg["agent"]["smoke_tickets"]]:
        graph.run(ticket)
    target = repo_path(cfg["paths"]["fixtures"]) / "llm"
    target.mkdir(parents=True, exist_ok=True)
    for path in set(graph.llm.used_files):
        if path.exists():
            shutil.copy(path, target / path.name)
    print(f"recorded {len(set(graph.llm.used_files))} answers to {target}")


def main() -> int:
    """Parse arguments and run the requested modes."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", default=["rules"])
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--record-fixtures", action="store_true")
    parser.add_argument(
        "--dev-sample", type=int, default=None, help="dev tickets for picking a model threshold (0 = all)"
    )
    args = parser.parse_args()
    dev_size = load_config()["agent"]["dev_sample_for_agent"] if args.dev_sample is None else args.dev_sample
    if args.smoke:
        return smoke()
    if args.record_fixtures:
        record_fixtures()
        return 0
    labels = load_labels()
    path = repo_path(load_config()["paths"]["reports"]) / "eval.json"
    results, test_rows = {}, {}
    for mode in args.modes:
        try:
            if mode == "tfidf_logreg":
                results[mode], test_rows[mode] = evaluate_tfidf(labels)
            else:
                results[mode], test_rows[mode] = evaluate_mode(mode, labels, dev_size)
        except QuotaExhausted as exc:
            print(f"[{mode}] stopped: {exc}. Answers so far are cached; run the same command later to resume.")
            return 2
    # Read the file again just before writing, so modes evaluated in parallel runs are all kept.
    report = load_existing(path)
    report["modes"].update(results)
    report["test_tickets"] = int(len(load_tickets("test")))
    report["evaluated_on"] = date.today().isoformat()
    report["target_precision"] = load_config()["agent"]["target_precision"]
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    save_thresholds(report)
    write_reports(report, test_rows)
    print(
        json.dumps(
            {
                m: {
                    k: report["modes"][m][k]
                    for k in (
                        "action_accuracy",
                        "auto_resolve_coverage",
                        "auto_resolve_precision",
                        "escalation_recall",
                        "unsafe_auto_reply_rate",
                    )
                }
                for m in report["modes"]
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
