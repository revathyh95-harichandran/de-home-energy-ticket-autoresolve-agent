# scripts
In plain words: small helper commands that glue the steps together.
In: `config.yaml` and the files the other steps wrote (`reports/*.json`, the databases).
Out: a dbt run with the right settings (`run_dbt.py`) and, later, charts and checks for the README.
Each script runs on its own with `python scripts/<name>.py`.
