"""Run `dbt build` with the assumptions from config.yaml, so no number is typed twice.

Run: python scripts/run_dbt.py
"""

import json
import shutil
import subprocess  # nosec B404 - runs the local dbt command with fixed arguments
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from resolver.config import load_config  # noqa: E402


def dbt_vars() -> dict:
    """Collect the minutes, hourly cost and model prices that the models need."""
    cfg = load_config()
    prices = {
        mode: [cfg[key]["price_usd_per_1m_input"], cfg[key]["price_usd_per_1m_output"]]
        for mode, key in (("agent", "model"), ("agent_local", "model_local"))
    }
    assumptions = cfg["assumptions"]
    return {
        "handling_minutes": assumptions["handling_minutes"],
        "eur_per_agent_hour": assumptions["eur_per_agent_hour"],
        "lookup_minutes_saved_on_route": assumptions["lookup_minutes_saved_on_route"],
        "prices": prices,
    }


def main() -> int:
    """Copy the example profile if needed, then run dbt build inside dbt_project/."""
    project = ROOT / "dbt_project"
    profile = project / "profiles.yml"
    if not profile.exists():
        shutil.copy(project / "profiles.yml.example", profile)
    command = [
        sys.executable,
        "-m",
        "dbt.cli.main",
        "build",
        "--profiles-dir",
        str(project),
        "--project-dir",
        str(project),
        "--vars",
        json.dumps(dbt_vars()),
    ]
    return subprocess.run(command, cwd=project, check=False).returncode  # nosec B603


if __name__ == "__main__":
    sys.exit(main())
