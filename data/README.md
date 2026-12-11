# data
In plain words: where the local databases live (not committed) plus small CSV samples (committed).
In: written by `python -m data_gen.generate`.
Out: `energy.duckdb` (account data, read-only for the agent), `proposals.duckdb` (proposals), `mart.duckdb` (dbt).
`sample/` shows the first 20 rows of each table so you can see the shape without running anything.
