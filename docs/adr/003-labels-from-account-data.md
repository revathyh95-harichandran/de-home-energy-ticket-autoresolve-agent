# ADR 003: Labels are computed from the account data

- Status: Accepted
- Date: 2026-12-11

## Context
In plain words: "my battery shows 0 %" has no single right answer. If the inverter is offline, a technician
must go; if the system is fine and it is November, an explanation is enough. A label typed by hand from
the text alone would be wrong about half the time.

## Decision
`data_gen/labels.py` computes intent, action, team and key facts from the synthetic account data at the
moment the ticket was written (telemetry of the last 7 days, bills already issued, feed-in state). No label
is typed by hand. Labels are stored apart and only the evaluation reads them.

## A lesson from the first run
The first generator version had 4-5 wordings per intent. On that text the keyword rules reached 98 % action
accuracy on the test set, which only showed that the text was too easy. I added more varied wording
(`data_gen/templates_extra.py`), regenerated the data, and did not change the keyword rules afterwards.
Rules and model both face the same new text. Results are in `reports/eval.md`.

## Trade-offs
Synthetic data is cleaner than real tickets, and I wrote both the generator and the rules. The results show
how the approach behaves, not how well it would do on a real inbox.
