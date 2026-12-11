"""Fail if any number in README.md is not found in reports/*.json.

Run: python scripts/check_readme_numbers.py   (exit code 1 lists the numbers that do not match)
Ignored: code blocks, inline code, link targets, image paths, model and article ids.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUMBER = re.compile(r"(?<![\w.,/-])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\w])|(?<![\w.,/-])\d+(?:\.\d+)?(?![\w])")


def readable_text(markdown: str) -> str:
    """Remove the parts of the README that are code, links or ids, not prose numbers."""
    text = re.sub(r"```.*?```", " ", markdown, flags=re.DOTALL)  # code and diagram blocks
    text = re.sub(r"`[^`]*`", " ", text)  # inline code
    text = re.sub(r"\]\([^)]*\)", "]", text)  # link and image targets
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"^\s*\d+\.\s", " ", text, flags=re.MULTILINE)  # numbered list markers
    text = re.sub(r"\b[A-Z]{1,4}-?\d+\b", " ", text)  # ids such as HC-05, T00950, E330, F1
    return text


def json_numbers(value, found: list[float]) -> None:
    """Collect every number in a JSON value, including numbers written inside strings (dates)."""
    if isinstance(value, bool):
        return
    if isinstance(value, int | float):
        found.append(float(value))
    elif isinstance(value, str):
        found.extend(float(n) for n in re.findall(r"\d+(?:\.\d+)?", value))
    elif isinstance(value, dict):
        for item in value.values():
            json_numbers(item, found)
    elif isinstance(value, list):
        for item in value:
            json_numbers(item, found)


def matches(token: str, pool: list[float]) -> bool:
    """True if the README number equals a JSON number (or a share x 100) at the precision shown."""
    decimals = len(token.split(".")[1]) if "." in token else 0
    value = float(token.replace(",", ""))
    return any(round(n, decimals) == value or round(n * 100, decimals) == value for n in pool)


def main() -> int:
    """Check every number and print the ones without a source."""
    pool: list[float] = []
    for path in sorted((ROOT / "reports").glob("*.json")):
        json_numbers(json.loads(path.read_text(encoding="utf-8")), pool)
    text = readable_text((ROOT / "README.md").read_text(encoding="utf-8"))
    tokens = NUMBER.findall(text)
    missing = sorted({t for t in tokens if not matches(t, pool)})
    if missing:
        print("README numbers not found in reports/*.json:", ", ".join(missing))
        return 1
    print(f"OK: all {len(tokens)} numbers in README.md match reports/*.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
