"""Write notebooks/walkthrough.ipynb and run it top to bottom (rules mode, no key needed).

Run: python scripts/build_notebook.py
"""

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent

CELLS = [
    (
        "md",
        "# One ticket, end to end\n\nIn plain words: we follow one synthetic test ticket through every step "
        "of the pipeline and print the real output of each step. This notebook runs in rules mode, so it needs "
        "no API key. The same steps run inside `resolver/graph.py`.",
    ),
    (
        "code",
        """import json, os, sys
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from resolver import rules
from resolver.config import load_config
from resolver.guardrails import apply_guardrails
from resolver.graph import run_lookups
from resolver.masking import customer_ref, mask_text
from resolver.safety import escalation_hits, safety_hits
from resolver.tickets import load_ticket
from resolver.tools import contact_values

example = Path("reports/walkthrough_example.json")
ticket_id = json.loads(example.read_text(encoding="utf-8"))["ticket_id"] if example.exists() else "T00905"
ticket = load_ticket(ticket_id)
print(ticket["ticket_id"], ticket["created_at"], ticket["channel"])""",
    ),
    ("md", "## 1. Raw ticket\nWhat the customer wrote. The names, phones and emails are fake."),
    ("code", "raw = f\"Subject: {ticket['subject']}\\n{ticket['body']}\"\nprint(raw)"),
    (
        "md",
        "## 2. Masked\nPersonal data is replaced before any model could see it. The customer becomes an opaque reference.",
    ),
    (
        "code",
        "masked, count = mask_text(raw, contact_values(ticket['customer_id']))\n"
        "print(masked)\nprint('\\nreplaced:', count, '| customer ref:', customer_ref(ticket['customer_id']))",
    ),
    (
        "md",
        "## 3. Safety rule\nDanger words and shutdown codes in English and German. A hit would end here with ESCALATE.",
    ),
    ("code", "print('safety hits:', safety_hits(masked))\nprint('escalation words:', escalation_hits(masked))"),
    (
        "md",
        "## 4. Understand\nIn rules mode: keyword intent and a confidence. In agent mode the model returns the same fields as JSON.",
    ),
    ("code", "understanding = rules.understand(masked)\nprint(understanding)"),
    (
        "md",
        "## 5. Lookups\nRead-only lookups. The code fills in the customer and the ticket time; the model never sees the customer id.",
    ),
    (
        "code",
        "calls = run_lookups(ticket, rules.plan_lookups(understanding['intent']), understanding['language'], 5)\n"
        "for call in calls:\n    print(call['tool'], json.dumps(call['result'], ensure_ascii=False, default=str)[:400], '\\n')",
    ),
    ("md", "## 6. Decision\nFixed decision rules turn the facts into an action, a team and a reply draft."),
    (
        "code",
        "results = {c['tool']: c['result'] for c in calls}\n"
        "decision = rules.decide(understanding['intent'], results, understanding['language'])\n"
        "decision['confidence'] = understanding['confidence']\nprint(json.dumps(decision, ensure_ascii=False, indent=1))",
    ),
    (
        "md",
        "## 7. Guardrails\nPlain-code rules have the last word: safety, allowlist + threshold, grounding, escalation words.",
    ),
    (
        "code",
        "cfg = load_config()\nthresholds = Path('reports/thresholds.json')\n"
        "threshold = json.loads(thresholds.read_text())['rules'] if thresholds.exists() else cfg['agent']['default_threshold']\n"
        "sources = json.dumps(results, ensure_ascii=False, default=str) + masked\n"
        "final = apply_guardrails(understanding['intent'], decision, safety_hits(masked), escalation_hits(masked),\n"
        "                         sources, threshold, cfg['intents']['auto_resolve_allowlist'])\n"
        "print('threshold for rules:', threshold)\nprint(json.dumps(final, ensure_ascii=False, indent=1))",
    ),
    ("md", "## 8. Proposal\nWhat would be saved with status PENDING for a person to approve, edit or reject."),
    (
        "code",
        "proposal = {'ticket_id': ticket['ticket_id'], 'action': final['action'], 'team': final['team'],\n"
        "            'reply': final['reply'] if final['action'] == 'AUTO_RESOLVE' else '',\n"
        "            'draft_for_colleague': final['reply'] if final['action'] == 'ROUTE' else '',\n"
        "            'guardrail_notes': final['guardrail_notes'], 'status': 'PENDING'}\n"
        "print(json.dumps(proposal, ensure_ascii=False, indent=1))",
    ),
    (
        "md",
        "## Same ticket in agent mode (recorded)\nThe README example ran this ticket through the best evaluated "
        "model mode. Its recorded steps are in `reports/walkthrough_example.json`:",
    ),
    (
        "code",
        "if example.exists():\n    recorded = json.loads(example.read_text(encoding='utf-8'))\n"
        "    print('mode:', recorded['mode'], '| intent:', recorded['intent'], '| action:', recorded['final_action'])\n"
        "    print('tools:', [c['tool'] for c in recorded['tool_calls']])\n    print('reply:', recorded['reply'])",
    ),
]


def main() -> None:
    """Build the notebook from CELLS, execute it, and save it with outputs."""
    notebook = nbformat.v4.new_notebook()
    notebook.cells = [
        nbformat.v4.new_markdown_cell(src) if kind == "md" else nbformat.v4.new_code_cell(src) for kind, src in CELLS
    ]
    notebook.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    NotebookClient(
        notebook, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(ROOT / "notebooks")}}
    ).execute()
    out = ROOT / "notebooks" / "walkthrough.ipynb"
    out.parent.mkdir(exist_ok=True)
    nbformat.write(notebook, out)
    print("wrote and ran", out.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main())
