"""Bootstrap 95 % confidence intervals for coverage, precision and escalation recall.

Run after the eval: python -m eval.bootstrap   (writes reports/eval_ci.json)
Resampling the 300 test tickets 1,000 times shows how much a KPI could move with a different sample.
"""

import json

import numpy as np
import pandas as pd

from resolver.config import load_config, repo_path

RESAMPLES, CONFIDENCE = 1000, 0.95


def kpis(rows: pd.DataFrame) -> dict:
    """The three KPIs for one (resampled) set of tickets; None when there is nothing to divide by."""
    auto = rows["action"] == "AUTO_RESOLVE"
    must = rows["true_action"] == "ESCALATE"
    good_auto = auto & rows["fully_ok"]
    return {
        "auto_resolve_coverage": auto.mean(),
        "auto_resolve_precision": good_auto.sum() / auto.sum() if auto.sum() else None,
        "escalation_recall": (must & (rows["action"] == "ESCALATE")).sum() / must.sum() if must.sum() else None,
    }


def interval(values: list) -> dict:
    """Percentile interval of the resampled values, ignoring samples where the KPI was undefined."""
    clean = [v for v in values if v is not None]
    if not clean:
        return {"low": None, "high": None, "defined_in": 0}
    tail = (1 - CONFIDENCE) / 2 * 100
    return {
        "low": round(float(np.percentile(clean, tail)), 4),
        "high": round(float(np.percentile(clean, 100 - tail)), 4),
        "defined_in": len(clean),
    }


def bootstrap(rows: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Resample tickets with replacement and collect an interval per KPI."""
    samples: dict[str, list] = {key: [] for key in kpis(rows)}
    for _ in range(RESAMPLES):
        sample = rows.iloc[rng.integers(0, len(rows), len(rows))]
        for key, value in kpis(sample).items():
            samples[key].append(value)
    point = kpis(rows)
    return {
        key: {"point": None if point[key] is None else round(float(point[key]), 4), **interval(values)}
        for key, values in samples.items()
    }


def main() -> None:
    """Compute intervals for every mode that has per-ticket rows."""
    rng = np.random.default_rng(load_config()["seed"])
    raw = repo_path(load_config()["paths"]["reports"]) / "raw"
    result = {"confidence": CONFIDENCE, "resamples": RESAMPLES, "modes": {}}
    for path in sorted(raw.glob("*_test.parquet")):
        mode = path.stem.replace("_test", "")
        result["modes"][mode] = bootstrap(pd.read_parquet(path), rng)
    out = repo_path(load_config()["paths"]["reports"]) / "eval_ci.json"
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
