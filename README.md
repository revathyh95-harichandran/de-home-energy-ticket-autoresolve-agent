# Home-energy ticket auto-resolve agent

Reads home-energy support tickets, checks the customer's installation, device and billing data through
read-only lookups, answers the simple ones, routes the rest with a ready summary, and sends every safety
case straight to a person.

In plain words: this repo is being built step by step. What works today is listed below; results and
charts are added once the evaluation has run.

## What runs today
- Synthetic data generator for a fictional provider (fixed seed): `python -m data_gen.generate`
- Masking of personal data, the safety word rule, read-only lookup tools and rules mode through the
  full pipeline graph
- Tests: `python -m pytest -q` (no API key needed)

## Setup
```
python -m venv .venv
.venv\Scripts\activate        # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python -m data_gen.generate
python -m pytest -q
```

Built by Revathy Harichandran · [LinkedIn](https://www.linkedin.com/in/revathy-harichandran) ·
[GitHub](https://github.com/revathyh95-harichandran)
