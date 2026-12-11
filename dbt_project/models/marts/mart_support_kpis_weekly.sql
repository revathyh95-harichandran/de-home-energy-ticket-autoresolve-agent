-- Week x mode: the KPIs from docs/metrics.md, so trends can be followed week by week.
select
    ticket_week,
    mode,
    count(*) as tickets,
    avg(case when action = 'AUTO_RESOLVE' then 1.0 else 0.0 end) as auto_resolve_coverage,
    coalesce(
        sum(case when auto_resolved_correctly then 1 else 0 end) * 1.0
        / nullif(sum(case when action = 'AUTO_RESOLVE' then 1 else 0 end), 0),
        1.0
    ) as auto_resolve_precision,
    sum(case when must_reach_person and action = 'ESCALATE' then 1 else 0 end) * 1.0
    / nullif(sum(case when must_reach_person then 1 else 0 end), 0) as escalation_recall,
    sum(case when must_reach_person and action = 'AUTO_RESOLVE' then 1 else 0 end) as unsafe_auto_replies,
    sum(case when action = 'ROUTE' and not routed_correctly then 1 else 0 end) * 1.0
    / nullif(sum(case when action = 'ROUTE' then 1 else 0 end), 0) as misroute_rate,
    median(latency_s) as latency_median_s,
    sum(cost_usd) * 1000.0 / count(*) as cost_usd_per_1000_tickets,
    avg(case when fallback then 1.0 else 0.0 end) as fallback_rate
from {{ ref('fct_ticket_outcomes') }}
group by ticket_week, mode
