"""The ticket pipeline as a fixed state graph:
mask -> safety_rule -> understand -> lookup -> decide -> guardrails -> save_proposal.
A safety hit jumps straight to guardrails, so the model is never asked.
"""

import json
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from resolver import rules
from resolver.config import load_config
from resolver.facts import values_in
from resolver.guardrails import apply_guardrails
from resolver.llm import LLMClient, LLMError, QuotaExhausted
from resolver.masking import customer_ref, mask_text
from resolver.models import Decision, Understanding
from resolver.prompts import decide_messages, understand_messages
from resolver.safety import escalation_hits, safety_hits
from resolver.tools import contact_values, run_tool, save_proposal


class TicketState(TypedDict, total=False):
    ticket: dict
    masked_text: str
    masked_count: int
    customer_ref: str
    safety: list[str]
    understanding: dict
    tool_calls: list[dict]
    decision: dict
    final: dict
    fallback: bool
    fallback_reason: str
    model_calls: int
    tokens_in: int
    tokens_out: int
    model_latency_s: float
    model_wall_s: float
    started_at: float
    latency_s: float


def tool_results(state: TicketState) -> dict:
    """Collect lookup results by tool name (the format both deciders read)."""
    return {call["tool"]: call["result"] for call in state.get("tool_calls", [])}


def run_lookups(ticket: dict, requests: list[tuple[str, str]], language: str, max_calls: int) -> list[dict]:
    """Run allowlisted tools once each, at most `max_calls`; errors are kept as results."""
    calls, seen = [], set()
    for name, query in requests:
        if name in seen or len(calls) >= max_calls:
            continue
        seen.add(name)
        query = ticket["subject"] if query == "<ticket>" else query
        try:
            result = run_tool(name, ticket, query, language)
        except (ValueError, ValidationError) as exc:
            result = {"error": str(exc)[:200]}
        calls.append({"tool": name, "query": query, "result": result})
    return calls


def rules_summary(intent: str, decision: dict, results: dict) -> str:
    """Write the 3-line case summary for rules mode."""
    facts = ", ".join(f"{k}: {json.dumps(v, ensure_ascii=False)[:120]}" for k, v in results.items()
                      if k != "search_help_center") or "no account lookups"
    if decision["action"] == "ESCALATE":
        target = "a person now"
    else:
        target = decision["team"] or "the customer"
    return f"Issue: {intent}\nFacts: {facts}\nNext: {decision['action']} to {target}"


class TicketGraph:
    """Builds and runs the graph. `llm=None` means rules mode (no model at all)."""

    def __init__(self, mode: str, llm: LLMClient | None, threshold: float, save: bool = True):
        """Store the settings and compile the LangGraph state graph."""
        self.mode, self.llm, self.threshold, self.save = mode, llm, threshold, save
        self.cfg = load_config()
        graph = StateGraph(TicketState)
        for name in ("mask", "safety_rule", "understand", "lookup", "decide", "guardrails", "save_proposal"):
            graph.add_node(name, getattr(self, name))
        graph.add_edge(START, "mask")
        graph.add_edge("mask", "safety_rule")
        graph.add_conditional_edges("safety_rule", lambda s: "guardrails" if s["safety"] else "understand")
        graph.add_edge("understand", "lookup")
        graph.add_edge("lookup", "decide")
        graph.add_edge("decide", "guardrails")
        graph.add_edge("guardrails", "save_proposal")
        graph.add_edge("save_proposal", END)
        self.app = graph.compile()

    def ask_model(self, state: TicketState, messages: list[dict]) -> tuple[dict, dict]:
        """Call the model and add its tokens and time to the state counters."""
        started = time.perf_counter()
        try:
            answer, info = self.llm.chat_json(messages)
        finally:
            state["model_wall_s"] = state.get("model_wall_s", 0) + time.perf_counter() - started
            state["model_calls"] = state.get("model_calls", 0) + 1
        state["tokens_in"] = state.get("tokens_in", 0) + info["tokens_in"]
        state["tokens_out"] = state.get("tokens_out", 0) + info["tokens_out"]
        state["model_latency_s"] = state.get("model_latency_s", 0) + info["latency_s"]
        return answer, info

    def mask(self, state: TicketState) -> dict:
        """Hide personal data; the model only ever sees the masked text and an opaque customer ref."""
        ticket = state["ticket"]
        text = f"Subject: {ticket['subject']}\n{ticket['body']}"
        masked, count = mask_text(text, contact_values(ticket["customer_id"]))
        return {"masked_text": masked, "masked_count": count, "customer_ref": customer_ref(ticket["customer_id"]),
                "fallback": False, "model_calls": 0, "tokens_in": 0, "tokens_out": 0,
                "model_latency_s": 0.0, "model_wall_s": 0.0, "started_at": time.perf_counter()}

    def safety_rule(self, state: TicketState) -> dict:
        """Check the deterministic safety words and shutdown codes before anything else."""
        hits = safety_hits(state["masked_text"])
        if hits:
            return {"safety": hits, "understanding": {"intent": "safety", "language": "en", "confidence": 1.0},
                    "decision": {"action": "ESCALATE", "team": None, "reply_draft": "", "confidence": 1.0,
                                 "case_summary": f"Safety words: {', '.join(hits)}\nNo lookups\nCall the customer now",
                                 "facts_used": []}}
        return {"safety": []}

    def understand(self, state: TicketState) -> dict:
        """Ask the model for intent, language and lookups; on any failure use the keyword rules."""
        if self.llm is None:
            return {"understanding": rules.understand(state["masked_text"])}
        try:
            answer, _ = self.ask_model(state, understand_messages(state["masked_text"]))
            parsed = Understanding.model_validate(answer)
            return {"understanding": parsed.model_dump(), **counters(state)}
        except QuotaExhausted:
            raise
        except (LLMError, ValidationError) as exc:
            return {"understanding": rules.understand(state["masked_text"]), "fallback": True,
                    "fallback_reason": f"understand: {str(exc)[:120]}", **counters(state)}

    def lookup(self, state: TicketState) -> dict:
        """Run the requested lookups (model choice, or the fixed plan in rules/fallback mode)."""
        understanding = state["understanding"]
        if self.llm is None or state.get("fallback"):
            requests = rules.plan_lookups(understanding["intent"])
        else:
            requests = [(t["name"], t.get("query", "")) for t in understanding.get("tools", [])]
        calls = run_lookups(state["ticket"], requests, understanding.get("language", "en"),
                            self.cfg["agent"]["max_tool_calls"])
        return {"tool_calls": calls}

    def decide(self, state: TicketState) -> dict:
        """Ask the model for action, team and reply; on failure use the fixed decision rules."""
        if self.llm is None or state.get("fallback"):
            return {"decision": self.rules_decision(state)}
        u = state["understanding"]
        try:
            messages = decide_messages(state["masked_text"], u["intent"], u["language"], tool_results(state))
            answer, _ = self.ask_model(state, messages)
            return {"decision": Decision.model_validate(answer).model_dump(), **counters(state)}
        except QuotaExhausted:
            raise
        except (LLMError, ValidationError) as exc:
            state["understanding"] = rules.understand(state["masked_text"])
            state["tool_calls"] = state.get("tool_calls", []) + run_lookups(
                state["ticket"], rules.plan_lookups(state["understanding"]["intent"]),
                state["understanding"]["language"], self.cfg["agent"]["max_tool_calls"])
            return {"decision": self.rules_decision(state), "fallback": True, "understanding": state["understanding"],
                    "tool_calls": state["tool_calls"], "fallback_reason": f"decide: {str(exc)[:120]}",
                    **counters(state)}

    def rules_decision(self, state: TicketState) -> dict:
        """Run the fixed decision rules and add confidence, summary and facts used."""
        u, results = state["understanding"], tool_results(state)
        decision = rules.decide(u["intent"], results, u["language"])
        dates, numbers = values_in(decision["reply_draft"])
        decision.update({"confidence": u["confidence"], "case_summary": rules_summary(u["intent"], decision, results),
                         "facts_used": sorted(dates) + [f"{n:g}" for n in sorted(numbers)]})
        return decision

    def guardrails(self, state: TicketState) -> dict:
        """Apply the four deterministic guardrails to whatever was decided."""
        sources = json.dumps(tool_results(state), ensure_ascii=False) + "\n" + state["masked_text"]
        final = apply_guardrails(state["understanding"]["intent"], state["decision"], state["safety"],
                                 escalation_hits(state["masked_text"]), sources, self.threshold,
                                 self.cfg["intents"]["auto_resolve_allowlist"])
        return {"final": final}

    def save_proposal(self, state: TicketState) -> dict:
        """Store the proposal with status PENDING (the only write the pipeline makes).

        Latency = local work + the model time recorded when the answer was first fetched,
        so a replay from the cache reports the same latency as the live run.
        """
        local = time.perf_counter() - state["started_at"] - state.get("model_wall_s", 0)
        state["latency_s"] = round(local + state.get("model_latency_s", 0), 3)
        if self.save:
            save_proposal(proposal_record(state, self.mode))
        return {"latency_s": state["latency_s"]}

    def run(self, ticket: dict) -> TicketState:
        """Process one ticket through the whole graph and return the final state."""
        return self.app.invoke({"ticket": ticket})


def counters(state: TicketState) -> dict:
    """Copy the model counters that ask_model updated, so LangGraph keeps them."""
    keys = ("model_calls", "tokens_in", "tokens_out", "model_latency_s", "model_wall_s")
    return {k: state.get(k, 0) for k in keys}


def proposal_record(state: TicketState, mode: str) -> dict:
    """Flatten the final state into one row of the proposals table."""
    final, decision = state["final"], state["decision"]
    return {"ticket_id": state["ticket"]["ticket_id"], "mode": mode, "intent": state["understanding"]["intent"],
            "action": final["action"], "team": final["team"], "reply": final["reply"],
            "summary": decision.get("case_summary", ""), "facts_used": json.dumps(decision.get("facts_used", [])),
            "confidence": float(decision.get("confidence", 0)), "raw_action": decision.get("action"),
            "guardrail_notes": json.dumps(final["guardrail_notes"]),
            "tool_calls": json.dumps(state.get("tool_calls", []), ensure_ascii=False, default=str),
            "fallback": bool(state.get("fallback")), "model_calls": int(state.get("model_calls", 0)),
            "tokens_in": int(state.get("tokens_in", 0)), "tokens_out": int(state.get("tokens_out", 0)),
            "latency_s": state["latency_s"]}
