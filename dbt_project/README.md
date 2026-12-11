# dbt_project
In plain words: turns raw tickets, labels and proposals into tables a dashboard can read (dbt + DuckDB).
In: `data/energy.duckdb` and `data/proposals.duckdb` (attached read-only), `reports/raw/*_test.parquet` from the eval.
Out: `data/mart.duckdb` with `fct_ticket_outcomes`, `mart_support_kpis_weekly`, `mart_intent_opportunity`.
Run `python scripts/run_dbt.py` (copies the profile, passes the assumptions from `config.yaml`, runs `dbt build`).
