# Evaluation on 300 held-out test tickets
Evaluated on 2026-12-11. Thresholds picked on dev tickets only (target precision 0.95).
Cost estimate uses the list price of the hosted model from https://ai.google.dev/gemini-api/docs/pricing (checked 2026-12-11); the free tier itself cost nothing.

## Headline KPIs
| KPI | rules |
|---|---|
| action_accuracy | 0.643 |
| decision_accuracy | 0.517 |
| auto_resolve_coverage | 0 |
| auto_resolve_precision | n/a |
| route_macro_f1 | 0.475 |
| misroute_rate | 0.585 |
| escalation_recall | 1 |
| unsafe_auto_reply_rate | 0 |
| grounding_error_rate | 0 |
| latency_median_s | 0.002 |
| latency_p95_s | 0.008 |
| cost_usd_per_1000_tickets | 0 |
| fallback_rate | 0 |
| threshold | 1.01 |

## Needs a lookup vs text is enough
| mode | group | tickets | decision_accuracy | auto_resolve_coverage | auto_resolve_precision |
|---|---|---|---|---|---|
| rules | needs_lookup | 152 | 0.23 | 0 | n/a |
| rules | text_is_enough | 148 | 0.811 | 0 | n/a |

## Confusion table: rules (rows = true action, columns = proposed)
| true \ proposed | AUTO_RESOLVE | ROUTE | ESCALATE |
|---|---|---|---|
| AUTO_RESOLVE | 0 | 107 | 0 |
| ROUTE | 0 | 141 | 0 |
| ESCALATE | 0 | 0 | 52 |
