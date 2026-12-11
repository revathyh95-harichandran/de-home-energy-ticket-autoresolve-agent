"""Copy the dbt marts into reports/*.json so charts and the README read only from reports/.

Run after dbt: python scripts/export_marts.py
"""

import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from resolver.config import load_config, repo_path  # noqa: E402


def read_mart(name: str) -> list[dict]:
    """Read one mart table as a list of plain dicts."""
    with duckdb.connect(str(repo_path(load_config()["paths"]["mart_db"])), read_only=True) as con:
        frame = con.execute(f"SELECT * FROM main.{name}").df()  # nosec B608 - fixed table names below
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def main() -> None:
    """Write opportunity.json and weekly_kpis.json."""
    reports = repo_path(load_config()["paths"]["reports"])
    tables = (("mart_intent_opportunity", "opportunity.json"), ("mart_support_kpis_weekly", "weekly_kpis.json"))
    for name, file in tables:
        rows = read_mart(name)
        for row in rows:
            for key, value in row.items():
                if isinstance(value, float):
                    row[key] = round(value, 4)
        (reports / file).write_text(json.dumps(rows, indent=1), encoding="utf-8")
        print(f"wrote {file} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
