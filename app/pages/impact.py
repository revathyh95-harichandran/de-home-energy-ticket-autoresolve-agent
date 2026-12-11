"""Impact page: KPI tiles per mode, precision vs coverage slider, opportunity ranking, weekly trend, cost."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from app.data import load_eval, mart_table
from resolver.config import load_config

st.title("Impact")
report = load_eval()
modes = list(report["modes"])
if not modes:
    st.info("Run `python -m eval.run_eval` first.")
    st.stop()
st.caption(f"Held-out test set: {report['test_tickets']} tickets (last 3 weeks), evaluated {report['evaluated_on']}.")

st.subheader("KPIs per mode")
# (key in eval.json, short label, shown as percent?)
TILES = [
    ("auto_resolve_coverage", "Auto-resolved", True),
    ("auto_resolve_precision", "Precision", True),
    ("escalation_recall", "Escalation recall", True),
    ("unsafe_auto_replies", "Unsafe replies", False),
    ("route_macro_f1", "Route F1", False),
    ("cost_usd_per_1000_tickets", "USD per 1k", False),
]


def show(value, percent: bool) -> str:
    """Format a KPI for a tile."""
    if value is None:
        return "n/a"
    return f"{value:.0%}" if percent else f"{value:.2f}".rstrip("0").rstrip(".")


for mode in modes:
    st.markdown(f"**{mode}**")
    cols = st.columns(len(TILES))
    for col, (key, label, percent) in zip(cols, TILES, strict=True):
        col.metric(label, show(report["modes"][mode].get(key), percent))

st.subheader("Precision vs coverage")
# Only modes with a confidence score have a precision vs coverage curve.
curve_modes = [m for m in modes if report["modes"][m].get("curve_test")]
mode = st.selectbox("Mode", curve_modes, index=len(curve_modes) - 1)
curve = pd.DataFrame(report["modes"][mode]["curve_test"])
picked = report["modes"][mode].get("threshold")
start = 1.0 if picked is None else float(min(picked, 1.0))
threshold = st.slider("Confidence threshold", 0.0, 1.0, start, 0.05)
point = curve.iloc[(curve["threshold"] - threshold).abs().argmin()]
precision = "n/a" if pd.isna(point["precision"]) else f"{point['precision']:.0%}"
st.write(
    f"At threshold {point['threshold']:.2f}: precision **{precision}**, auto-resolves "
    f"**{point['coverage']:.0%}** of test tickets. Threshold picked on dev: {report['modes'][mode]['threshold']}."
)
# Both axes run from 0 to 100% so modes can be compared by eye; the dashed line is the precision target.
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.plot(curve["coverage"] * 100, curve["precision"] * 100, color="#257de0", linewidth=2)
ax.scatter([point["coverage"] * 100], [point["precision"] * 100], s=60, color="#257de0", zorder=3)
target = load_config()["agent"]["target_precision"] * 100
ax.axhline(target, color="#7a7a7a", linestyle="--", linewidth=1)
ax.text(1, target + 1.5, f"target {target:.0f}%", fontsize=8, color="#4a4a4a")
ax.set(xlim=(0, 100), ylim=(0, 105), xlabel="auto-resolved share of test tickets (%)", ylabel="precision (%)")
ax.tick_params(labelsize=8)
ax.spines[["top", "right"]].set_visible(False)
st.pyplot(fig)

st.subheader("Which use case to automate first?")
opportunity = mart_table("mart_intent_opportunity")
if not opportunity.empty:
    chosen = opportunity[opportunity["mode"] == mode].sort_values("minutes_saved_per_week", ascending=False)
    st.bar_chart(chosen, x="intent", y="minutes_saved_per_week", horizontal=True)
    st.dataframe(chosen, hide_index=True)

st.subheader("Weekly trend (test weeks)")
weekly = mart_table("mart_support_kpis_weekly")
if not weekly.empty:
    st.line_chart(
        weekly[weekly["mode"] == mode], x="ticket_week", y=["auto_resolve_coverage", "auto_resolve_precision"]
    )

st.subheader("Cost and latency per mode")
st.dataframe(
    pd.DataFrame(
        {
            m: {
                k: report["modes"][m].get(k)
                for k in (
                    "latency_median_s",
                    "latency_p95_s",
                    "tokens_in_per_ticket",
                    "tokens_out_per_ticket",
                    "cost_usd_per_1000_tickets",
                    "fallback_rate",
                )
            }
            for m in modes
        }
    )
)

st.subheader("Assumptions (simulated, from config.yaml)")
st.json(load_config()["assumptions"])
