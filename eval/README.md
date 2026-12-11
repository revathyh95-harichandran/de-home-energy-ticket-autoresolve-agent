# eval
In plain words: measures every mode on the 300 held-out test tickets (last 3 weeks), never tuned on them.
In: tickets + hidden labels from the database; cached model answers; `config.yaml` (prices, target precision).
Out: `reports/eval.json`, `reports/eval.md`, `reports/failures.md`, `reports/thresholds.json`.
Run `python -m eval.run_eval --modes rules agent`; `--smoke` replays 30 recorded tickets with no key.
