# ADR 002: Deterministic guardrails around the model

- Status: Accepted
- Date: 2026-12-11

## Context
In plain words: a language model can be confident and wrong. A wrong answer about a burning smell, or an
invented payment date, is worse than no answer.

## Decision
Four plain-code rules run after every decision, whoever made it (model or rules):
1. Safety tickets never get an auto-reply (word list in English and German + shutdown error codes, checked
   before the model runs).
2. Auto-resolve only for an intent allowlist and confidence at or above a threshold. The threshold is the
   lowest one that reaches the target precision on dev tickets; test tickets are never used to pick it.
3. Grounding check: every number and date in the reply must appear in the lookup results or in the
   customer's own text; otherwise the ticket is routed with the draft attached for the colleague.
4. Cancellation, legal threats and strong anger go to a person.

Each rule has its own test in `tests/test_guardrails.py`.

## Trade-offs
Word lists over-escalate a little (a harmless "water" mention goes to a person). I accept that: a missed
safety ticket is far more costly than an extra escalation.
