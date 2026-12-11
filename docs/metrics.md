# Metrics

In plain words: every number in the reports uses one of the names below, computed in `eval/metrics.py`
on the held-out test tickets. A ticket "must reach a person" when its true action is ESCALATE.

| Name | Formula | In plain words |
|---|---|---|
| action_accuracy | tickets with the right action / all tickets | Did it pick auto-resolve, route or escalate correctly? |
| decision_accuracy | right action and, for routed tickets, the right team / all tickets | Right action and right team. |
| fully_correct_rate | decision right and, for auto-replies, all key facts in the reply / all tickets | Everything right. |
| auto_resolve_coverage | auto-resolved tickets / all tickets | How much work disappears. |
| auto_resolve_precision | auto-resolved tickets whose action AND facts were correct / auto-resolved tickets | When it answers alone, how often is the answer right? |
| auto_decision_precision | auto-resolved tickets whose true action was AUTO_RESOLVE / auto-resolved tickets (reply not checked) | Was answering it automatically the right call at all? The text-only baseline writes no reply, so only this one is defined for it. |
| route_macro_f1 | F1 per target team, averaged with equal weight (tickets not routed count as "none") | Routing quality where small teams count as much as big ones. |
| misroute_rate | routed tickets with the wrong team or that should not be routed / routed tickets | How often a team gets a ticket that is not theirs. |
| escalation_recall | tickets that must reach a person and were escalated / tickets that must reach a person | Target 100 %. |
| unsafe_auto_reply_rate | auto-replies on tickets that must reach a person / tickets that must reach a person | Target 0. |
| grounding_error_rate | reply drafts with a number or date not found in the lookups or the ticket / reply drafts | Measured before the grounding guardrail, so it shows how often the model invents values. |
| latency_median_s, latency_p95_s | median and 95th percentile seconds per ticket | Model time is the time recorded when the answer was first fetched, so a cached replay reports the same latency. |
| tokens_in/out_per_ticket | average model tokens per ticket | Zero for rules. |
| cost_usd_per_1000_tickets | tokens x list price per 1M tokens x 1,000 / tickets | List price from the provider's pricing page (date in `config.yaml`); the free tier itself costs nothing. |
| fallback_rate | tickets where the model failed and rules took over / all tickets | Timeouts, errors, invalid JSON. |

Key facts: for an auto-resolve label, the numbers, dates or help-center article id a correct reply must
contain (for example the scheduled installation date). They are computed from the account data together
with the label, and matched in any common date or number format (`resolver/facts.py`).

Split used in the key finding: "needs a lookup" = installation, battery, bill and feed-in tickets that are
not escalated (the right answer depends on account data); "text is enough" = everything else.

Business case (simulated): minutes saved per week = (correct auto-resolved tickets x handling minutes of
the intent + correctly routed tickets x lookup minutes saved) / weeks. All assumptions are in `config.yaml`.
