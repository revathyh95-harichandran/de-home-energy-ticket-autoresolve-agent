# data_gen
In plain words: the synthetic data generator for a fictional home-energy provider (fixed seed 42).
In: settings from `config.yaml`. Nothing real goes in; names and addresses are fake.
Out: DuckDB tables (customers, installations, telemetry, bills, feed-in, help center, tickets, labels) and CSV samples in `data/sample/`.
Labels are computed from the account data in `labels.py`, never typed by hand.
