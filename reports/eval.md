# Evaluation on 300 held-out test tickets
Evaluated on 2026-12-12. Thresholds picked on dev tickets only (target precision 0.95).
- rules: threshold 1.01 picked on all 900 dev tickets.
- agent_local: threshold 1.01 picked on a fixed random sample of 100 of the 900 dev tickets (seed 42), because the local model answers slowly on a laptop.
- agent: threshold 0.85 picked on a fixed random sample of 100 of the 900 dev tickets (seed 42), to stay within the free daily model quota.
Cost estimate uses the list price of the hosted model from https://aistudio.google.com/docs/pricing (checked 2026-12-11); the free tier itself cost nothing.

## Headline KPIs
auto_resolve_precision = full precision (decision + grounded reply: right action and every key fact in the reply); auto_decision_precision = decision-only precision (right action, reply not checked).

| KPI | rules | tfidf_logreg | agent_local | agent |
|---|---|---|---|---|
| action_accuracy | 0.643 | 0.75 | 0.643 | 0.873 |
| decision_accuracy | 0.517 | 0.707 | 0.54 | 0.873 |
| auto_resolve_coverage | 0 | 0.373 | 0 | 0.243 |
| auto_resolve_precision | n/a | n/a | n/a | 0.863 |
| auto_decision_precision | n/a | 0.643 | n/a | 0.973 |
| route_macro_f1 | 0.475 | 0.5 | 0.532 | 0.808 |
| misroute_rate | 0.585 | 0.353 | 0.555 | 0.206 |
| escalation_recall | 1 | 1 | 1 | 1 |
| unsafe_auto_reply_rate | 0 | 0 | 0 | 0 |
| grounding_error_rate | 0 | n/a | 0.068 | 0.182 |
| latency_median_s | 0.003 | 0.001 | 22.39 | 1.754 |
| latency_p95_s | 0.008 | 0.001 | 35.565 | 6.877 |
| cost_usd_per_1000_tickets | 0 | 0 | 0 | 0.966 |
| fallback_rate | 0 | 0 | 0.07 | 0.017 |
| threshold | 1.01 | n/a | 1.01 | 0.85 |

## Needs a lookup vs text is enough
| mode | group | tickets | decision_accuracy | auto_resolve_coverage | auto_resolve_precision | auto_decision_precision |
|---|---|---|---|---|---|---|
| rules | needs_lookup | 152 | 0.23 | 0 | n/a | n/a |
| rules | text_is_enough | 148 | 0.811 | 0 | n/a | n/a |
| tfidf_logreg | needs_lookup | 152 | 0.421 | 0.553 | n/a | 0.524 |
| tfidf_logreg | text_is_enough | 148 | 1 | 0.189 | n/a | 1 |
| agent_local | needs_lookup | 152 | 0.309 | 0 | n/a | n/a |
| agent_local | text_is_enough | 148 | 0.777 | 0 | n/a | n/a |
| agent | needs_lookup | 152 | 0.75 | 0.296 | 0.778 | 0.956 |
| agent | text_is_enough | 148 | 1 | 0.189 | 1 | 1 |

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

## Confusion table: agent_local (rows = true action, columns = proposed)
| true \ proposed | AUTO_RESOLVE | ROUTE | ESCALATE |
|---|---|---|---|
| AUTO_RESOLVE | 0 | 106 | 1 |
| ROUTE | 0 | 141 | 0 |
| ESCALATE | 0 | 0 | 52 |

## Confusion table: agent (rows = true action, columns = proposed)
| true \ proposed | AUTO_RESOLVE | ROUTE | ESCALATE |
|---|---|---|---|
| AUTO_RESOLVE | 71 | 36 | 0 |
| ROUTE | 2 | 139 | 0 |
| ESCALATE | 0 | 0 | 52 |
