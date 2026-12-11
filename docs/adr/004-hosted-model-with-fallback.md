# ADR 004: Hosted free-tier model with a rules fallback

- Status: Accepted
- Date: 2026-12-11

## Context
In plain words: I want a capable model without paying, and a ticket must never get lost because the model
was slow, rate-limited or returned broken JSON.

## Decision
The agent calls a free-tier Flash-class model through an OpenAI-compatible endpoint (model id pinned in
`config.yaml`), with a 10 s timeout and strict JSON validated by Pydantic. On timeout, error or invalid
JSON the same graph falls back to `resolver/rules.py` and marks the ticket `fallback=true`. Every answer is
cached on disk by prompt hash, so a rerun never calls the API twice and the eval can resume after a quota
stop. Only synthetic, masked text is ever sent. Billing stays off. A local model through Ollama
(`agent_local`) uses the same code path.

## Trade-offs
The free tier has small daily limits, so the threshold for the hosted model is picked on a fixed sample of
dev tickets, not all of them. Latency depends on the provider; the cost shown is the list price as if paid.
