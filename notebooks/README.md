# notebooks
In plain words: `walkthrough.ipynb` follows one test ticket through every step and prints the real output.
In: the synthetic database and `reports/walkthrough_example.json` (which ticket to follow).
Out: masked text, safety check, intent, lookups, decision, guardrails and the proposal, in rules mode (no key).
Rebuild and rerun it with `python scripts/build_notebook.py`.
