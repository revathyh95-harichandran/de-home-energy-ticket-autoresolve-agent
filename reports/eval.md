# Evaluation on 300 held-out test tickets
Evaluated on 2026-12-11. Thresholds picked on dev tickets only (target precision 0.95).
- rules: threshold 1.01 picked on all 900 dev tickets.
Cost estimate uses the list price of the hosted model from https://aistudio.google.com/docs/pricing (checked 2026-12-11); the free tier itself cost nothing.

## Headline KPIs
| KPI | rules | tfidf_logreg |
|---|---|---|
| action_accuracy | 0.643 | 0.75 |
| decision_accuracy | 0.517 | 0.707 |
| auto_resolve_coverage | 0 | 0.373 |
| auto_resolve_precision | n/a | n/a |
| auto_decision_precision | n/a | 0.643 |
| route_macro_f1 | 0.475 | 0.5 |
| misroute_rate | 0.585 | 0.353 |
| escalation_recall | 1 | 1 |
| unsafe_auto_reply_rate | 0 | 0 |
| grounding_error_rate | 0 | n/a |
| latency_median_s | 0.008 | 0.009 |
| latency_p95_s | 0.023 | 0.009 |
| cost_usd_per_1000_tickets | 0 | 0 |
| fallback_rate | 0 | 0 |
| threshold | 1.01 | n/a |

## Needs a lookup vs text is enough
| mode | group | tickets | decision_accuracy | auto_resolve_coverage | auto_resolve_precision | auto_decision_precision |
|---|---|---|---|---|---|---|
| rules | needs_lookup | 152 | 0.23 | 0 | n/a | n/a |
| rules | text_is_enough | 148 | 0.811 | 0 | n/a | n/a |
| tfidf_logreg | needs_lookup | 152 | 0.421 | 0.553 | n/a | 0.524 |
| tfidf_logreg | text_is_enough | 148 | 1 | 0.189 | n/a | 1 |

## Confusion table: rules (rows = true action, columns = proposed)
| true \ proposed | AUTO_RESOLVE | ROUTE | ESCALATE |
|---|---|---|---|
| AUTO_RESOLVE | 0 | 107 | 0 |
| ROUTE | 0 | 141 | 0 |
| ESCALATE | 0 | 0 | 52 |

## Confusion table: tfidf_logreg (rows = true action, columns = proposed)
| true \ proposed | AUTO_RESOLVE | ROUTE | ESCALATE |
|---|---|---|---|
| AUTO_RESOLVE | 72 | 35 | 0 |
| ROUTE | 40 | 101 | 0 |
| ESCALATE | 0 | 0 | 52 |
