"""Agent console: pick a ticket, see what the pipeline did step by step, then approve, edit or reject."""

import streamlit as st

from app.data import record_review, stored_status
from resolver.modes import make_graph
from resolver.tickets import load_tickets

st.title("Agent console")
st.caption("Synthetic tickets from the held-out test weeks. Personal data is masked before any model step.")

# A link like ?mode=agent&ticket=T00950 opens a given ticket (used for the README screenshot).
MODES = ["rules", "agent", "agent_local"]
wanted_mode = st.query_params.get("mode", "rules")
mode = st.radio(
    "Mode",
    MODES,
    horizontal=True,
    index=MODES.index(wanted_mode) if wanted_mode in MODES else 0,
    help="agent = hosted model (cached answers are replayed; new ones need a key). Rules needs nothing.",
)
tickets = load_tickets("test")
labels = {t["ticket_id"]: f"{t['ticket_id']} · {t['subject']}" for t in tickets}
ids = list(labels)
wanted_ticket = st.query_params.get("ticket", ids[0])
ticket_id = st.selectbox(
    "Ticket", ids, index=ids.index(wanted_ticket) if wanted_ticket in ids else 0, format_func=labels.get
)
ticket = next(t for t in tickets if t["ticket_id"] == ticket_id)


@st.cache_data(show_spinner="Running the pipeline...")
def run(ticket_id: str, mode: str) -> dict:
    """Run one ticket (cached per ticket and mode, so the page stays fast)."""
    chosen = next(t for t in load_tickets("test") if t["ticket_id"] == ticket_id)
    return make_graph(mode, save=False).run(chosen)


state = run(ticket_id, mode)
final, decision = state["final"], state["decision"]

left, right = st.columns(2)
with left:
    st.subheader("1. Masked ticket")
    st.code(state["masked_text"], language=None)
    st.caption(f"{state['masked_count']} personal values replaced · customer ref {state['customer_ref']}")
    st.subheader("2. Safety rule")
    st.write("Hit: " + ", ".join(state["safety"]) if state["safety"] else "No safety words found.")
    st.subheader("3. Lookups (read-only)")
    for call in state.get("tool_calls", []):
        with st.expander(call["tool"]):
            st.json(call["result"])
    if not state.get("tool_calls"):
        st.write("No lookups for this ticket.")
with right:
    st.subheader("4. Proposal")
    st.metric("Action", final["action"], final["team"] or "")
    st.write(
        f"Intent: `{state['understanding']['intent']}` · confidence {decision.get('confidence', 0):.2f}"
        + (" · **fallback to rules**" if state.get("fallback") else "")
    )
    for note in final["guardrail_notes"]:
        st.warning(f"Guardrail: {note}")
    st.text_area("Case summary", decision.get("case_summary", ""), height=100, disabled=True)
    reply = st.text_area("Reply draft (edit before approving)", final["reply"], height=160)
    st.caption(f"Status: {stored_status(ticket_id, mode) or 'not stored yet'} · latency {state['latency_s']} s")
    approve, edit, reject = st.columns(3)
    if approve.button("Approve", type="primary"):
        record_review(state, mode, "APPROVED", None)
        st.success("Approved")
    if edit.button("Save edit"):
        record_review(state, mode, "EDITED", reply)
        st.success("Edited reply saved")
    if reject.button("Reject"):
        record_review(state, mode, "REJECTED", None)
        st.info("Rejected")
