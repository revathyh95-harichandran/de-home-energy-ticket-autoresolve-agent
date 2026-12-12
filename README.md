# Home-energy ticket auto-resolve agent

![Python](https://img.shields.io/badge/Python-3.11-3776AB) ![LangGraph](https://img.shields.io/badge/LangGraph-state%20graph-1C3C3C) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688) ![dbt](https://img.shields.io/badge/dbt-duckdb-FF694B) ![tests](https://img.shields.io/badge/tests-37%20pytest-brightgreen) ![CI](https://github.com/revathyh95-harichandran/de-home-energy-ticket-autoresolve-agent/actions/workflows/ci.yml/badge.svg)

**Most tickets at a home-energy provider can be answered from data the company already has.
This agent masks personal data and checks devices and bills through read-only lookups.
It answers only when the facts back it up. On 300 held-out tickets needing account data,
it gets action and team right 75 % of the time. Keyword rules get 23 %. Every safety ticket
goes to a person.**

| Agent console: proposal, lookups and reply draft | Before → After: one ticket by hand vs through the pipeline |
|---|---|
| ![Agent console](docs/screenshots/agent_console.png) | ![Before and after](reports/before_after.png) |

**Stack:** Python 3.11 · LangGraph · Pydantic · Gemini (hosted, free tier) · Ollama (local) · FastAPI · DuckDB ·
dbt-duckdb · scikit-learn (TF-IDF baseline) · Streamlit · pytest · GitHub Actions

Built by **Revathy Harichandran** · [LinkedIn](https://www.linkedin.com/in/revathy-harichandran) · [GitHub](https://github.com/revathyh95-harichandran)

> **Read this in 60 seconds**
>
> **Problem.** A fictional home-energy provider (solar, batteries, heat pumps, wallboxes, a dynamic tariff)
> gets more tickets than it can read. Most simple ones ("battery shows 0 %", "why is my bill higher?") can be
> answered from data the company already has, but staff open several systems per ticket, and urgent safety
> tickets wait in the same queue.
>
> **What it does.** Hides personal data, catches safety words first, lets a language model understand the
> ticket and choose read-only lookups, proposes an action, and lets plain-code guardrails have the last word.
>
> **Results on 300 held-out tickets:**
> 1. The hosted-model agent auto-resolves 24 % of tickets at 86 % full precision (decision + grounded reply), threshold 0.85 picked on a fixed random 100 of the 900 dev tickets. That is below the 95 % target: on the dev sample this threshold reached 96 %, so the small dev sample was too optimistic.
> 2. Escalation recall 100 %, 0 unsafe auto-replies.
> 3. Right action and team on the same tickets, split by whether the answer needs account data:
>
> | Right action and team | Needs a lookup | Text is enough |
> |---|---|---|
> | hosted-model agent | 75 % | 100 % |
> | local-model agent | 31 % | 78 % |
> | text-only ML | 42 % | 100 % |
> | rules | 23 % | 81 % |
>
> Cost: 0.97 USD per 1,000 tickets at list price; median 1.75 s per ticket.

## Before and after

In plain words: what changes for the support team.

| | Before (by hand) | After (this pipeline) |
|---|---|---|
| Personal data | Visible to everyone who opens the ticket | Masked before any model step |
| Safety tickets | Wait in the same queue | Word rule sends them straight to a person; the model is never asked |
| Finding the facts | Several systems per ticket, about 8 minutes in the example | Read-only lookups in seconds |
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

In plain words: the same 300 tickets from the last 3 weeks went through each mode;
thresholds were picked on earlier weeks only. Full tables: [reports/eval.md](reports/eval.md).

| KPI | Rules | Text-only ML | Agent (local model) | Agent (hosted model) |
|---|---|---|---|---|
| Right action and team | 52 % | 71 % | 54 % | 87 % |
| Auto-resolved (coverage) | 0 % | 37 % | 0 % | 24 % |
| Full precision (decision + grounded reply) | n/a | n/a | n/a | 86 % |
| Decision-only precision (reply not checked) | n/a | 64 % | n/a | 97 % |
| Routing macro-F1 | 0.47 | 0.50 | 0.53 | 0.81 |
| Misroute rate | 58 % | 35 % | 55 % | 21 % |
| Escalation recall | 100 % | 100 % | 100 % | 100 % |
| Unsafe auto-replies | 0 | 0 | 0 | 0 |
| Grounding errors in drafts | 0 % | n/a | 7 % | 18 % |
| Fallback rate | 0 % | 0 % | 7 % | 2 % |
| Median latency (s) | 0.00 | 0.00 | 22.39 | 1.75 |
| p95 latency (s) | 0.01 | 0.00 | 35.56 | 6.88 |
| USD per 1,000 tickets (list price) | 0.00 | 0.00 | 0.00 | 0.97 |

![Right action and team by ticket type](docs/images/accuracy_by_group.png)

![Precision vs coverage](docs/images/precision_coverage.png)

![Impact page with the precision vs coverage slider](docs/screenshots/impact.png)

**Key finding.** On tickets that need account data, the hosted-model agent beats rules (75 % vs 23 %), and the hosted-model agent beats text-only ML (75 % vs 42 %). On tickets where the text is enough, the hosted-model agent beats rules (100 % vs 81 %). Text-only ML, which never looks at account data, gets 42 % of the lookup tickets right and 100 % of the others: the right answer to 'my battery shows 0 %' is not in the text.

## Skills shown

In plain words: where to look in the repo for each skill.

| Skill | Where |
|---|---|
| Agent with tool calls (fixed state graph) | `resolver/graph.py`, `resolver/tools.py`, `resolver/prompts.py` |
| Safety and guardrails | `resolver/safety.py`, `resolver/guardrails.py`, `resolver/facts.py`, `tests/` |
| Privacy (masking before any model call) | `resolver/masking.py`, `tests/test_masking.py` |
| Evaluation with a held-out set | `eval/run_eval.py`, `eval/metrics.py`, `docs/metrics.md` |
| Classical ML baseline | `eval/baselines.py` (TF-IDF + logistic regression, text only) |
| Statistics | `eval/bootstrap.py` (bootstrap confidence intervals), threshold choice on dev data |
| APIs and databases | `api/main.py` (FastAPI), DuckDB read-only connection in `resolver/db.py` |
| Data modelling | `dbt_project/` (staging, fact and mart models with tests) |
| Business case | `dbt_project/models/marts/mart_intent_opportunity.sql`, `eval/queue_replay.py` (queue replay) |
| Dashboard | `app/` (Streamlit console and impact page) |

## One ticket's journey

In plain words: a real example from the test set, step by step (full version in
[notebooks/walkthrough.ipynb](notebooks/walkthrough.ipynb)).

Ticket T00962, agent mode:

```text
Subject: No charge stored
Hello,
The app shows no charge stored at all, the house runs on grid power all the time.

Best regards
[NAME]
[EMAIL]
Customer no. [CUSTOMER_NUMBER]
```

- Masking replaced 3 personal values.
- Safety rule: no hit. Intent: `battery_zero`.
- Lookups: get_device_health.
- Reply: "An empty battery at night is normal when there is little sun. Over the last 7 days, your average solar generation was 9.2 kWh per day and your lowest battery percentage reached 0.0 %. If you have further questions, please check our help center."
- Action: AUTO_RESOLVE in 2.24 s.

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
`make smoke` replays recorded model answers for 30 tickets without a key.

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

- 3,000 customers in Berlin, Brandenburg and the rest of Germany, 68 % of tickets in German.
- Installations with a status pipeline, 197,834 days of device telemetry, monthly bills and feed-in payments.
- 25 help-center articles in English and German.
- 1,200 tickets over 12 weeks with typos, vague dates, two questions in one, angry tone and
  personal data inside the text (2,979 personal values in total).
- 46 % of tickets need an account lookup to find the right action; 3.4 % are safety tickets.

Labels (intent, action, team, key facts) are computed from the account data at the time of the ticket, never
typed by hand ([ADR 003](docs/adr/003-labels-from-account-data.md)). Samples: [data/sample/](data/sample/).

## Data preparation

In plain words: personal data is removed before anything leaves the database.

`resolver/masking.py` replaces names, emails, phone numbers, street addresses, postcodes, IBAN-like strings and
customer numbers. The test in `tests/test_masking.py` checks all 2,979 personal values
in the tickets: 0 of them are left after masking. The customer travels as an opaque
reference; the code, not the model, fills in the customer for each lookup.

## Modelling

In plain words: the model reads and writes, plain code checks.

- **Rules mode**: keyword intent, a fixed lookup plan per intent and fixed decision rules (`resolver/rules.py`).
  It is the baseline and the fallback.
- **Agent mode**: a LangGraph state graph ([ADR 001](docs/adr/001-state-graph-not-free-loop.md)). The model
  (`gemini-3.5-flash-lite` hosted, or `qwen2.5:3b` local) returns strict JSON validated by Pydantic: first intent,
  language and up to 5 lookups, then action, team, reply, a three-line summary, facts used and a confidence.
  At most 2 model calls per ticket, 10 s timeout, and any failure falls back to rules ([ADR 004](docs/adr/004-hosted-model-with-fallback.md)).
- **Guardrails** ([ADR 002](docs/adr/002-deterministic-guardrails.md)): safety tickets never get an auto-reply;
  auto-resolve only for allowlisted intents above a confidence threshold picked on dev tickets (target precision
  95 %); every number and date in a reply must appear in the lookups; cancellation, legal threats and
  anger go to a person.

## Evaluation

In plain words: what worked, what did not, and why.

| Mode | Needs a lookup | Text is enough |
|---|---|---|
| Rules | 23 % | 81 % |
| Text-only ML | 42 % | 100 % |
| Agent (local model) | 31 % | 78 % |
| Agent (hosted model) | 75 % | 100 % |

- Auto-resolve coverage: the hosted-model agent beats rules (24 % vs 0 %).
- Routing macro-F1: the hosted-model agent beats rules (0.81 vs 0.47).
- Escalation recall: the hosted-model agent and rules are level (100 % vs 100 %).
- Grounding: 18 % of the reply drafts from the hosted-model agent had a number or date not found in the lookups; the grounding guardrail turned those into routed drafts instead of replies.
- Fallback: 2 % of tickets fell back to rules (timeout, error or invalid JSON).
- Weak spot: full precision on test is 86 %, below the 95 % target, although the threshold reached 96 % on 100 dev tickets. A larger dev sample or a stricter threshold would be needed before switching auto-replies on.
- Rules auto-resolve nothing: on dev tickets their best precision stayed below the 95 % target, mostly because a keyword such as 'battery' also appears in warranty or offer questions.
- Bootstrap 95 % interval for precision: 78 % to 94 % (1,000 resamples).
- Bootstrap 95 % interval for coverage: 19 % to 29 % (1,000 resamples).

![Confusion table](docs/images/confusion_main.png)

The worst mistakes with reasons are listed in [reports/failures.md](reports/failures.md).

## Deployment

In plain words: it runs locally; nothing is deployed.

`api/main.py` serves `POST /tickets` (returns the proposal) and `GET /health`. The Streamlit app has an agent
console (approve, edit or reject writes back to the proposals table) and an impact page with the precision vs
coverage slider. The dbt project builds the marts the impact page reads.

![Minutes saved per intent](docs/images/opportunity.png)

![Cost and latency per mode](docs/images/cost_latency.png)

The minutes are simulated from assumptions in `config.yaml` (handling minutes per intent, EUR 35 per
agent hour); they show which use case to automate first, not a promise.

## Honest limits

In plain words: what this project does not prove.

- All data is synthetic, and I wrote both the generator and the keyword rules. Real tickets are messier.
- One author, no user research, no real support team reviewed the replies.
- The business case is simulated; the assumptions are in `config.yaml`.
- It runs locally; it is not deployed or load-tested.
- The local-model agent threshold was picked on a fixed random 100 of the 900 dev tickets (the local model is slow on a laptop), not all of them, so the threshold is less certain.
- The hosted-model agent threshold was picked on a fixed random 100 of the 900 dev tickets (to stay within the free daily model quota), not all of them, so the threshold is less certain.

## What I'd build next

- A Power BI page on the same marts (exported to Parquet).
- Connect to a real helpdesk API in shadow mode (proposals only, people still answer).
- A ticket volume forecast per intent.
- Serve the lookups as an MCP tool server.
- Tracing of every step, and a feedback loop that learns from rejected proposals.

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
