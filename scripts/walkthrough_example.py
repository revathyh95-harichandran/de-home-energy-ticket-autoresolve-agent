"""Follow one real test ticket through every step; save the steps as JSON and draw before_after.png.

Run: python scripts/walkthrough_example.py
"""

import json
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.labels import load_labels  # noqa: E402
from resolver.config import load_config, repo_path  # noqa: E402
from resolver.facts import facts_present  # noqa: E402
from resolver.modes import make_graph  # noqa: E402
from resolver.tickets import load_tickets  # noqa: E402

SYSTEMS = ["CRM (who is it?)", "Installation planner", "Monitoring portal", "Billing system"]


def main_mode() -> str:
    """Use the hosted agent if it was evaluated, else the local agent, else rules."""
    modes = json.loads((repo_path("reports") / "eval.json").read_text(encoding="utf-8"))["modes"]
    return next(m for m in ("agent", "agent_local", "rules") if m in modes)


def candidates(mode: str):
    """Yield (ticket, state) for test tickets about an empty battery, by email, with personal data."""
    labels = load_labels().set_index("ticket_id")
    graph = make_graph(mode, save=False, offline=True)
    for ticket in load_tickets("test"):
        label = labels.loc[ticket["ticket_id"]]
        if label["true_intent"] != "battery_zero" or label["true_action"] != "AUTO_RESOLVE":
            continue
        if ticket["channel"] != "email" or "@" not in ticket["body"]:
            continue
        state = graph.run(ticket)
        if facts_present(state["final"]["reply"] or "", json.loads(label["key_facts"])):
            yield ticket, state


def pick_ticket(mode: str) -> tuple[dict, dict]:
    """Prefer a ticket the mode auto-resolved; else one it proposed to auto-resolve but the guardrails held back."""
    held_back = None
    for ticket, state in candidates(mode):
        if state["final"]["action"] == "AUTO_RESOLVE":
            return ticket, state
        if held_back is None and state["decision"]["action"] == "AUTO_RESOLVE":
            held_back = (ticket, state)
    if held_back is None:
        raise SystemExit("no suitable ticket found")
    return held_back


def steps(ticket: dict, state: dict, mode: str) -> dict:
    """Collect the output of every step in plain JSON."""
    return {
        "mode": mode,
        "ticket_id": ticket["ticket_id"],
        "raw_text": f"Subject: {ticket['subject']}\n{ticket['body']}",
        "masked_text": state["masked_text"],
        "personal_values_masked": state["masked_count"],
        "safety_hits": state["safety"],
        "intent": state["understanding"]["intent"],
        "language": state["understanding"].get("language"),
        "tool_calls": [{"tool": c["tool"], "result": c["result"]} for c in state["tool_calls"]],
        "decision": state["decision"],
        "final_action": state["final"]["action"],
        "guardrail_notes": state["final"]["guardrail_notes"],
        "reply": state["final"]["reply"],
        "latency_s": state["latency_s"],
        "manual_lookup_minutes": load_config()["assumptions"]["manual_lookup_minutes"],
        "manual_lookup_minutes_total": sum(load_config()["assumptions"]["manual_lookup_minutes"]),
    }


def panel(ax, title: str, blocks: list[tuple[str, str]], color: str) -> None:
    """Draw one side of the picture: a title and labelled text blocks."""
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=13, color="#191919", fontweight="bold")
    y = 0.98
    for label, text in blocks:
        ax.text(0, y, label, fontsize=9, color=color, fontweight="bold", va="top", transform=ax.transAxes)
        wrapped = "\n".join(textwrap.fill(line, 62) for line in text.splitlines() if line.strip())
        ax.text(
            0, y - 0.045, wrapped, fontsize=8, color="#191919", va="top", family="monospace", transform=ax.transAxes
        )
        y -= 0.07 + 0.033 * (wrapped.count("\n") + 1)


def draw(example: dict) -> None:
    """Before (manual lookups, raw personal data) next to after (masked, facts found, grounded reply)."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 7.5))
    minutes = example["manual_lookup_minutes"]
    lookups = "\n".join(f"{i + 1}. {s}: ~{m} min" for i, (s, m) in enumerate(zip(SYSTEMS, minutes, strict=True)))
    panel(
        left,
        "Before: by hand",
        [
            ("Raw ticket (synthetic personal data)", example["raw_text"]),
            (f"{len(SYSTEMS)} manual lookups (assumed minutes, config.yaml)", lookups),
            ("Time to the facts", f"~{example['manual_lookup_minutes_total']} min before writing a reply"),
        ],
        "#c0392b",
    )
    facts = "\n".join(
        f"{c['tool']}: {json.dumps(c['result'], ensure_ascii=False)[:150]}"
        for c in example["tool_calls"]
        if c["tool"] != "search_help_center"
    )
    panel(
        right,
        f"After: {example['mode']} mode",
        [
            ("Masked ticket", example["masked_text"]),
            ("Facts found (read-only lookups)", facts),
            ("Grounded reply", example["reply"]),
            ("Action and time", f"{example['final_action']} in {example['latency_s']} s"),
            ("Guardrail notes", "; ".join(example["guardrail_notes"]) or "none"),
        ],
        "#257de0",
    )
    fig.savefig(repo_path("reports") / "before_after.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    """Pick the ticket, save the steps and the picture."""
    mode = main_mode()
    ticket, state = pick_ticket(mode)
    example = steps(ticket, state, mode)
    (repo_path("reports") / "walkthrough_example.json").write_text(
        json.dumps(example, indent=1, ensure_ascii=False, default=str), encoding="utf-8"
    )
    draw(example)
    print("example ticket", example["ticket_id"], "mode", mode)


if __name__ == "__main__":
    main()
