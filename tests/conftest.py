"""Shared test setup: make sure the synthetic data exists and keep test proposals in a temp file."""

import pytest

from resolver.config import db_path, load_config


@pytest.fixture(scope="session", autouse=True)
def synthetic_data():
    """Build the synthetic database once if it is missing (takes about 15 seconds)."""
    if not db_path().exists():
        from data_gen.generate import main
        main()


@pytest.fixture(autouse=True)
def temp_proposals(tmp_path):
    """Point the proposals database to a temporary file for each test."""
    paths = load_config()["paths"]
    original = paths["proposals_db"]
    paths["proposals_db"] = str(tmp_path / "proposals.duckdb")
    yield tmp_path / "proposals.duckdb"
    paths["proposals_db"] = original
