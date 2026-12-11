# ADR 001: A fixed state graph, not a free agent loop

- Status: Accepted
- Date: 2026-12-11

## Context
In plain words: a ticket must always pass the same checks in the same order, and I must be able to explain
afterwards why it ended where it did.

## Decision
I use a LangGraph `StateGraph` with fixed nodes: mask, safety rule, understand, lookup, decide, guardrails,
save. The only branch is the safety rule: a hit jumps to guardrails and the model is never asked. The model
chooses which lookups to run (from an allowlist, at most 5), but not the order of the steps.

## Options considered
| Option | Good | Bad |
|---|---|---|
| Free tool-calling loop | flexible | can skip masking or guardrails, hard to test, cost per ticket varies |
| Fixed graph (chosen) | every step testable, same path every time, bounded cost | less flexible for very unusual tickets |

## Trade-offs
The understand step returns the lookups it wants in one answer, so a ticket costs at most two model calls.
That keeps the free-tier quota usable. A follow-up lookup after seeing a first result is not possible.
