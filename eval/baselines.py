"""Text-only baseline: TF-IDF + logistic regression predicts action and team from the ticket text alone.

It never looks at account data, so it shows what the lookups add. Trained on the 900 dev tickets only.
"""

import time

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from eval.metrics import add_correct_flags, by_group, by_intent, confusion, core_kpis, run_kpis
from resolver.masking import mask_text
from resolver.tickets import load_tickets
from resolver.tools import contact_values


def masked_texts(tickets: list[dict]) -> list[str]:
    """Mask each ticket the same way the pipeline does, so the baseline sees the same text."""
    return [mask_text(f"{t['subject']}\n{t['body']}", contact_values(t["customer_id"]))[0] for t in tickets]


def target(labels: pd.DataFrame) -> pd.Series:
    """One class per decision: 'ROUTE|billing', 'AUTO_RESOLVE|', 'ESCALATE|'."""
    return labels["true_action"] + "|" + labels["true_team"].fillna("")


def train(dev: list[dict], labels: pd.DataFrame):
    """Fit TF-IDF (words and character pieces) + logistic regression on the dev tickets."""
    y = target(labels.set_index("ticket_id").loc[[t["ticket_id"] for t in dev]])
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=2000, C=5.0),
    )
    model.fit(masked_texts(dev), y)
    return model


def predict_rows(model, test: list[dict], labels: pd.DataFrame) -> pd.DataFrame:
    """Predict action and team for every test ticket and attach the labels."""
    started = time.perf_counter()
    texts = masked_texts(test)
    predicted = model.predict(texts)
    confidence = model.predict_proba(texts).max(axis=1)
    per_ticket = (time.perf_counter() - started) / len(test)
    rows = pd.DataFrame(
        {
            "ticket_id": [t["ticket_id"] for t in test],
            "action": [p.split("|")[0] for p in predicted],
            "team": [p.split("|")[1] or None for p in predicted],
            "reply": "",
            "reply_draft": "",
            "intent": "",
            "confidence": confidence,
            "grounding_errors": 0,
            "notes": "",
            "latency_s": per_ticket,
            "model_calls": 0,
            "tokens_in": 0,
            "tokens_out": 0,
            "fallback": False,
            "fallback_reason": "",
            "tools": "",
        }
    )
    return add_correct_flags(rows.merge(labels, on="ticket_id"))


def evaluate_tfidf(labels: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Train on dev, measure on test with the same KPI functions as the other modes."""
    dev = load_tickets("dev")
    model = train(dev, labels)
    rows = predict_rows(model, load_tickets("test"), labels)
    result = {
        **core_kpis(rows),
        **run_kpis(rows, 0, 0),
        "confusion": confusion(rows),
        "by_group": by_group(rows),
        "by_intent": by_intent(rows),
        "threshold": None,
        "dev_tickets_used": len(dev),
        "note": "predicts action and team only; it writes no reply, so auto-replies cannot contain the facts",
    }
    # No reply text, so precision with facts is not defined, overall or per group.
    result["auto_resolve_precision"] = None
    for group in result["by_group"].values():
        group["auto_resolve_precision"] = None
    result["grounding_error_rate"] = None
    result["curve_test"] = []
    result["curve_dev"] = []
    result["latency_median_s"] = round(float(np.median(rows["latency_s"])), 4)
    return result, rows
