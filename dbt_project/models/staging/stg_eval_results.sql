-- Per-ticket judgement from the evaluation (were the facts in the reply right?).
-- The mode comes from the file name, e.g. reports/raw/agent_test.parquet -> agent.
select
    ticket_id,
    regexp_extract(filename, '([a-z_]+)_test\.parquet$', 1) as mode,
    facts_ok,
    fully_ok
from read_parquet('{{ var("eval_results_glob") }}', filename = true)
