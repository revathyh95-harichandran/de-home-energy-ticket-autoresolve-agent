"""Load config.yaml once so every module reads the same settings."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def load_config() -> dict[str, Any]:
    """Read config.yaml from the repo root and return it as a dict."""
    with open(ROOT / "config.yaml", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def repo_path(relative: str) -> Path:
    """Turn a path from config.yaml into an absolute path inside the repo."""
    return ROOT / relative


def db_path() -> Path:
    """Return the path of the local DuckDB file."""
    return repo_path(load_config()["paths"]["db"])
