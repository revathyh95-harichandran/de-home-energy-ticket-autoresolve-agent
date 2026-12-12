# Home-energy ticket auto-resolve agent

![Python](https://img.shields.io/badge/Python-3.11-3776AB) ![LangGraph](https://img.shields.io/badge/LangGraph-state%20graph-1C3C3C) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688) ![dbt](https://img.shields.io/badge/dbt-duckdb-FF694B) ![tests](https://img.shields.io/badge/tests-37%20pytest-brightgreen) ![CI](https://github.com/revathyh95-harichandran/de-home-energy-ticket-autoresolve-agent/actions/workflows/ci.yml/badge.svg)

**Most tickets at a home-energy provider can be answered from data the company already has.
This agent masks personal data and checks devices and bills through read-only lookups.
It answers only when the facts back it up. On {{eval.test_tickets|int}} held-out tickets needing account data,
it gets action and team right {{eval.modes.agent.by_group.needs_lookup.decision_accuracy|pct}} of the time. Keyword rules get {{eval.modes.rules.by_group.needs_lookup.decision_accuracy|pct}}. Every safety ticket
goes to a person.**

| Agent console: proposal, lookups and reply draft | Before → After: one ticket by hand vs through the pipeline |
|---|---|
| ![Agent console](docs/screenshots/agent_console.png) | ![Before and after](reports/before_after.png) |

**Stack:** Python 3.11 · LangGraph · Pydantic · Gemini (hosted, free tier) · Ollama (local) · FastAPI · DuckDB ·
dbt-duckdb · scikit-learn (TF-IDF baseline) · Streamlit · pytest · GitHub Actions

Built by **Revathy Harichandran** · [LinkedIn](https://www.linkedin.com/in/revathy-harichandran) · [GitHub](https://github.com/revathyh95-harichandran)

> **Read this in {{facts.readme_read_seconds}} seconds**
>
> **Problem.** A fictional home-energy provider (solar, batteries, heat pumps, wallboxes, a dynamic tariff)
> gets more tickets than it can read. Most simple ones ("battery shows 0 %", "why is my bill higher?") can be
> answered from data the company already has, but staff open several systems per ticket, and urgent safety
> tickets wait in the same queue.
>
> **What it does.** Hides personal data, catches safety words first, lets a language model understand the
> ticket and choose read-only lookups, proposes an action, and lets plain-code guardrails have the last word.
>
> **Results on {{eval.test_tickets|int}} held-out tickets:**
{{block:headline}}

## Before and after

In plain words: what changes for the support team.

| | Before (by hand) | After (this pipeline) |
|---|---|---|
| Personal data | Visible to everyone who opens the ticket | Masked before any model step |
| Safety tickets | Wait in the same queue | Word rule sends them straight to a person; the model is never asked |
| Finding the facts | Several systems per ticket, about {{walkthrough_example.manual_lookup_minutes_total}} minutes in the example | Read-only lookups in seconds |
| Simple tickets | Answered by hand | Auto-resolved only when confident and every number is grounded |
| Other tickets | Read again by whoever picks them up | Routed to a team with a three-line summary and a reply draft |

## How it works

In plain words: every ticket takes the same fixed path, and only the middle steps use the model.

```mermaid
flowchart LR
    T[Ticket] --> M[Mask personal data]
    M --> S{Safety rule}
    S -- hit --> G[Guardrails]
    S -- no hit --> U[Understand: intent, language, which lookups]
    U --> L[Read-only lookups]
    L --> D[Decide: action, team, reply, summary]
    D --> G
    G --> A[AUTO_RESOLVE]
    G --> R[ROUTE to a team]
    G --> E[ESCALATE to a person]
```

One ticket and the tools it calls:

```mermaid
sequenceDiagram
    participant Q as Ticket queue
    participant P as Pipeline
    participant LM as Language model
    participant DB as Account data (read-only)
    Q->>P: new ticket
    P->>P: mask personal data, check safety words
    P->>LM: masked text
    LM-->>P: intent + lookups to run
    P->>DB: get_device_health, search_help_center
    DB-->>P: facts
    P->>LM: masked text + facts
    LM-->>P: action, reply draft, summary, confidence
    P->>P: guardrails (allowlist, threshold, grounding, escalation words)
    P->>Q: proposal saved as PENDING
```

## Results

In plain words: the same {{eval.test_tickets|int}} tickets from the last {{facts.test_weeks}} weeks went through each mode;
thresholds were picked on earlier weeks only. Full tables: [reports/eval.md](reports/eval.md).

{{block:results_table}}

![Right action and team by ticket type](docs/images/accuracy_by_group.png)

![Precision vs coverage](docs/images/precision_coverage.png)

![Impact page with the precision vs coverage slider](docs/screenshots/impact.png)

{{block:key_finding}}

## Skills shown

In plain words: where to look in the repo for each skill.

| Skill | Where |
|---|---|
| Agent with tool calls (fixed state graph) | `resolver/graph.py`, `resolver/tools.py`, `resolver/prompts.py` |
| Safety and guardrails | `resolver/safety.py`, `resolver/guardrails.py`, `resolver/facts.py`, `tests/` |
| Privacy (masking before any model call) | `resolver/masking.py`, `tests/test_masking.py` |
| Evaluation with a held-out set | `eval/run_eval.py`, `eval/metrics.py`, `docs/metrics.md` |
| Classical ML baseline | {{block:baseline_where}} |
| Statistics | {{block:stats_where}} |
| APIs and databases | `api/main.py` (FastAPI), DuckDB read-only connection in `resolver/db.py` |
| Data modelling | `dbt_project/` (staging, fact and mart models with tests) |
| Business case | `dbt_project/models/marts/mart_intent_opportunity.sql`{{block:business_where}} |
| Dashboard | `app/` (Streamlit console and impact page) |

## One ticket's journey

In plain words: a real example from the test set, step by step (full version in
[notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb)).

{{block:journey}}

## How to run

In plain words: everything runs on a laptop; rules mode needs no key.

```bash
python -m venv .venv
.venv\Scripts\activate             # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
make data      # python -m data_gen.generate
make eval      # python -m eval.run_eval --modes rules
make dbt       # python scripts/run_dbt.py
make app       # python -m streamlit run app/streamlit_app.py
make test      # python -m pytest -q
```

For the hosted model, copy `.env.example` to `.env` and add a free Google AI Studio key (no billing), then
`python -m eval.run_eval --modes agent`. Answers are cached, so a second run makes no API calls.
`make smoke` replays recorded model answers for {{facts.smoke_tickets}} tickets without a key.

## Business understanding

In plain words: which tickets cost staff time, and which of them a machine may answer.

Tickets grow faster than customers. The questions that come back again and again are about installation
dates, an empty battery, a higher bill, a missing feed-in payment and meter readings. The answer to most of
them is already in a system, but finding it means opening the CRM, the installation planner, the monitoring
portal and billing. Safety reports (burning smell, sparks, water near the battery, shutdown error codes) must
never wait. The KPIs are defined in [docs/metrics.md](docs/metrics.md): auto-resolve coverage and precision,
routing macro-F1 and misroute rate, escalation recall (target 100 %) and unsafe auto-replies (target zero).

## Data understanding

In plain words: all data is synthetic, made by a script with a fixed seed, for a provider that does not exist.

- {{profile.rows.customers|int}} customers in Berlin, Brandenburg and the rest of Germany, {{profile.german_share|pct}} of tickets in German.
- Installations with a status pipeline, {{profile.rows.telemetry_daily|int}} days of device telemetry, monthly bills and feed-in payments.
- {{facts.help_articles}} help-center articles in English and German.
- {{profile.rows.tickets|int}} tickets over {{facts.weeks}} weeks with typos, vague dates, two questions in one, angry tone and
  personal data inside the text ({{profile.personal_values_in_tickets|int}} personal values in total).
- {{profile.needs_lookup_share|pct}} of tickets need an account lookup to find the right action; {{profile.safety_share|pct1}} are safety tickets.

Labels (intent, action, team, key facts) are computed from the account data at the time of the ticket, never
typed by hand ([ADR 003](docs/adr/003-labels-from-account-data.md)). Samples: [data/sample/](data/sample/).

## Data preparation

In plain words: personal data is removed before anything leaves the database.

`resolver/masking.py` replaces names, emails, phone numbers, street addresses, postcodes, IBAN-like strings and
customer numbers. The test in `tests/test_masking.py` checks all {{profile.personal_values_in_tickets|int}} personal values
in the tickets: {{block:masking_left}} of them are left after masking. The customer travels as an opaque
reference; the code, not the model, fills in the customer for each lookup.

## Modelling

In plain words: the model reads and writes, plain code checks.

- **Rules mode**: keyword intent, a fixed lookup plan per intent and fixed decision rules (`resolver/rules.py`).
  It is the baseline and the fallback.
- **Agent mode**: a LangGraph state graph ([ADR 001](docs/adr/001-state-graph-not-free-loop.md)). The model
  (`{{facts.model_id}}` hosted, or `{{facts.local_model_id}}` local) returns strict JSON validated by Pydantic: first intent,
  language and up to {{facts.max_tool_calls}} lookups, then action, team, reply, a three-line summary, facts used and a confidence.
  At most {{facts.max_model_calls_per_ticket}} model calls per ticket, {{facts.timeout_s}} s timeout, and any failure falls back to rules ([ADR 004](docs/adr/004-hosted-model-with-fallback.md)).
- **Guardrails** ([ADR 002](docs/adr/002-deterministic-guardrails.md)): safety tickets never get an auto-reply;
  auto-resolve only for allowlisted intents above a confidence threshold picked on dev tickets (target precision
  {{facts.target_precision|pct}}); every number and date in a reply must appear in the lookups; cancellation, legal threats and
  anger go to a person.

## Evaluation

In plain words: what worked, what did not, and why.

{{block:lookup_split}}

{{block:evaluation_text}}

![Confusion table](docs/images/confusion_main.png)

The worst mistakes with reasons are listed in [reports/failures.md](reports/failures.md).

## Deployment

In plain words: it runs locally; nothing is deployed.

`api/main.py` serves `POST /tickets` (returns the proposal) and `GET /health`. The Streamlit app has an agent
console (approve, edit or reject writes back to the proposals table) and an impact page with the precision vs
coverage slider. The dbt project builds the marts the impact page reads.

![Minutes saved per intent](docs/images/opportunity.png)

![Cost and latency per mode](docs/images/cost_latency.png)

The minutes are simulated from assumptions in `config.yaml` (handling minutes per intent, EUR {{facts.eur_per_agent_hour}} per
agent hour); they show which use case to automate first, not a promise.

## Honest limits

In plain words: what this project does not prove.

- All data is synthetic, and I wrote both the generator and the keyword rules. Real tickets are messier.
- One author, no user research, no real support team reviewed the replies.
- The business case is simulated; the assumptions are in `config.yaml`.
- It runs locally; it is not deployed or load-tested.
{{block:threshold_limits}}

## What I'd build next

{{block:next_steps}}

## Glossary

- **Coverage**: the share of tickets answered automatically.
- **Precision**: of the tickets answered automatically, the share that were answered correctly.
- **Recall**: of the tickets that needed something (here: a person), the share that got it.
- **Macro-F1**: the F1 score of each team averaged with equal weight, so small teams count as much as big ones.
- **Grounding**: every number or date in a reply can be found in the looked-up data.
- **Fallback**: when the model fails, rules take over for that ticket.
- **Guardrail**: a plain-code rule that can overrule the model.
- **Agent**: a program where a language model decides some of the steps, here which lookups to run and what to propose.
- **Tool call**: the model asks the program to run a named function, here a read-only lookup.
- **Held-out set**: tickets kept aside and only used once, at the end, to measure the result.

---

Built by Revathy Harichandran · [LinkedIn](https://www.linkedin.com/in/revathy-harichandran) ·
[GitHub](https://github.com/revathyh95-harichandran)
