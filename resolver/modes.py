"""Build the ticket graph for a mode: rules (no model), agent (hosted model) or agent_local (Ollama)."""

import json
from pathlib import Path

from resolver.config import load_config, repo_path
from resolver.graph import TicketGraph
from resolver.llm import LLMClient

MODEL_SETTINGS = {"agent": "model", "agent_local": "model_local"}


def chosen_threshold(mode: str) -> float:
    """Return the threshold the eval picked on the dev set, or the default before any eval ran."""
    path = repo_path(load_config()["paths"]["reports"]) / "thresholds.json"
    if path.exists():
        picked = json.loads(path.read_text(encoding="utf-8"))
        if mode in picked:
            return float(picked[mode])
    return float(load_config()["agent"]["default_threshold"])


def make_client(mode: str, cache_dir: Path | None = None, offline: bool = False) -> LLMClient | None:
    """Return the model client for a mode, or None for rules mode."""
    if mode == "rules":
        return None
    cfg = load_config()
    settings = cfg[MODEL_SETTINGS[mode]]
    return LLMClient(settings, cache_dir or repo_path(cfg["paths"]["llm_cache"]), offline=offline)


def make_graph(mode: str, threshold: float | None = None, save: bool = True, cache_dir: Path | None = None,
               offline: bool = False) -> TicketGraph:
    """Build the graph for a mode with its model client and threshold."""
    if mode not in ("rules", *MODEL_SETTINGS):
        raise ValueError(f"unknown mode: {mode}")
    picked = chosen_threshold(mode) if threshold is None else threshold
    return TicketGraph(mode, make_client(mode, cache_dir, offline), picked, save=save)
