"""Draw every chart in docs/images/ from reports/*.json (never by hand).

Run: python scripts/make_charts.py
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPORTS, IMAGES = ROOT / "reports", ROOT / "docs" / "images"
# One fixed color per mode (validated categorical order), so a mode looks the same in every chart.
MODE_COLOR = {"rules": "#257de0", "tfidf_logreg": "#f47230", "agent_local": "#00b894", "agent": "#f2a600"}
MODE_NAME = {
    "rules": "rules",
    "tfidf_logreg": "text-only ML",
    "agent_local": "agent (local model)",
    "agent": "agent (hosted model)",
}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def load(name: str):
    """Read a JSON file from reports/."""
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def modes_in(report: dict) -> list[str]:
    """Modes present in the report, in the fixed order."""
    return [m for m in MODE_COLOR if m in report["modes"]]


def main_mode(report: dict) -> str:
    """The mode the single-mode charts show: the hosted agent if it ran, else the next best."""
    return next(m for m in ("agent", "agent_local", "rules") if m in report["modes"])


def style(ax, title: str) -> None:
    """Quiet axes: light grid, no top/right frame, title says what is shown."""
    ax.set_title(title, loc="left", color=TEXT, fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name: str) -> None:
    """Save a chart as PNG and close it."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMAGES / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def accuracy_by_group(report: dict) -> None:
    """Bars: decision accuracy per mode, for 'needs a lookup' vs 'text is enough' tickets."""
    modes, groups = modes_in(report), ["needs_lookup", "text_is_enough"]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    width = 0.8 / len(modes)
    for i, mode in enumerate(modes):
        values = [report["modes"][mode]["by_group"][g]["decision_accuracy"] or 0 for g in groups]
        xs = [g + i * width - 0.4 + width / 2 for g in range(len(groups))]
        bars = ax.bar(xs, values, width * 0.9, color=MODE_COLOR[mode], label=MODE_NAME[mode])
        ax.bar_label(bars, labels=[f"{v:.0%}" for v in values], fontsize=8, color=TEXT, padding=2)
    ax.set_xticks(range(len(groups)), ["needs a lookup", "text is enough"])
    ax.set_ylim(0, 1.1)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    # Legend below the axis labels, so it never sits on top of a bar or its label.
    ax.legend(frameon=False, fontsize=8, ncol=len(modes), loc="upper center", bbox_to_anchor=(0.5, -0.12))
    style(ax, f"Right action and team, {report['test_tickets']} held-out tickets")
    save(fig, "accuracy_by_group.png")


def precision_coverage(report: dict) -> None:
    """Lines: precision vs share auto-resolved over the threshold; the picked threshold is marked."""
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    # The outcome at the picked threshold goes into the legend, so no text sits on top of the lines.
    for mode in modes_in(report):
        data = report["modes"][mode]
        points = [p for p in data["curve_test"] if p["precision"] is not None]
        if not points:
            continue
        chosen = [p for p in points if p["threshold"] == data["threshold"]]
        if chosen:
            outcome = (
                f"threshold {data['threshold']}: {chosen[0]['precision']:.0%} precision, "
                f"{chosen[0]['coverage']:.0%} auto-resolved"
            )
        else:
            outcome = "no threshold reached the target on dev: auto-resolves nothing"
        ax.plot(
            [p["coverage"] for p in points],
            [p["precision"] for p in points],
            color=MODE_COLOR[mode],
            linewidth=2,
            label=f"{MODE_NAME[mode]} - {outcome}",
        )
        if chosen:
            ax.scatter(
                [chosen[0]["coverage"]],
                [chosen[0]["precision"]],
                s=60,
                color=MODE_COLOR[mode],
                edgecolor="white",
                linewidth=2,
                zorder=3,
            )
    target = report["target_precision"]
    ax.axhline(target, color=MUTED, linestyle="--", linewidth=1)
    ax.text(0.01, target + 0.015, f"target precision {target:.0%}", fontsize=8, color=MUTED)
    # Zoom to where the lines are (a 0-100 % axis left most of the chart empty), with a little margin.
    curves = [p for m in modes_in(report) for p in report["modes"][m]["curve_test"] if p["precision"] is not None]
    ax.set_xlim(0, min(1, max(p["coverage"] for p in curves) + 0.05))
    ax.set_ylim(max(0, round(min(p["precision"] for p in curves) - 0.1, 1)), 1.0)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("share of test tickets auto-resolved", color=MUTED, fontsize=9)
    ax.set_ylabel("precision", color=MUTED, fontsize=9)
    # Legend below the chart, so it never covers a line.
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.2))
    style(ax, "Precision vs coverage over the confidence threshold (test set)")
    save(fig, "precision_coverage.png")


def confusion_heatmap(report: dict) -> None:
    """Heatmap: true action vs proposed action for the main mode (one blue ramp, counts written in)."""
    mode = main_mode(report)
    table = report["modes"][mode]["confusion"]
    labels = list(table)
    values = [[table[t][p] for p in labels] for t in labels]
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    ax.imshow(values, cmap="Blues")
    for i, row in enumerate(values):
        for j, value in enumerate(row):
            ax.text(
                j,
                i,
                str(value),
                ha="center",
                va="center",
                fontsize=10,
                color="white" if value > max(map(max, values)) / 2 else TEXT,
            )
    ax.set_xticks(range(3), labels, fontsize=8)
    ax.set_yticks(range(3), labels, fontsize=8)
    ax.set_xlabel("proposed", color=MUTED, fontsize=9)
    ax.set_ylabel("true", color=MUTED, fontsize=9)
    ax.set_title(f"Action confusion: {MODE_NAME[mode]}", loc="left", color=TEXT, fontsize=11)
    save(fig, "confusion_main.png")


def opportunity(report: dict) -> None:
    """Horizontal bars: staff minutes saved per week by intent for the main mode (simulated assumptions)."""
    mode = main_mode(report)
    rows = sorted([r for r in load("opportunity.json") if r["mode"] == mode], key=lambda r: r["minutes_saved_per_week"])
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    bars = ax.barh(
        [r["intent"] for r in rows], [r["minutes_saved_per_week"] for r in rows], color=MODE_COLOR[mode], height=0.6
    )
    ax.bar_label(bars, labels=[f"{r['minutes_saved_per_week']:.0f}" for r in rows], fontsize=8, color=TEXT, padding=3)
    style(ax, f"Minutes saved per week by intent, {MODE_NAME[mode]} (simulated)")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID)
    save(fig, "opportunity.png")


def cost_latency(report: dict) -> None:
    """Two small charts stacked (never one dual-axis chart): cost per 1,000 tickets and median latency.

    Horizontal bars keep the mode names level, so no label runs into the next chart.
    """
    modes = list(reversed(modes_in(report)))  # first mode on top
    fig, axes = plt.subplots(2, 1, figsize=(6.4, 4.0))
    for ax, key, title in (
        (axes[0], "cost_usd_per_1000_tickets", "USD per 1,000 tickets (list price)"),
        (axes[1], "latency_median_s", "Median seconds per ticket"),
    ):
        values = [report["modes"][m][key] for m in modes]
        bars = ax.barh([MODE_NAME[m] for m in modes], values, color=[MODE_COLOR[m] for m in modes], height=0.6)
        # A tiny non-zero value printed as 0.00 looks like missing data, so it says "< 0.01" instead.
        labels = ["< 0.01" if 0 < v < 0.005 else f"{v:.2f}" for v in values]
        ax.bar_label(bars, labels=labels, fontsize=8, color=TEXT, padding=3)
        ax.set_xlim(0, max(values) * 1.15 or 1)
        style(ax, title)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
    fig.tight_layout(h_pad=1.5)
    save(fig, "cost_latency.png")


def main() -> None:
    """Draw all charts."""
    report = load("eval.json")
    accuracy_by_group(report)
    precision_coverage(report)
    confusion_heatmap(report)
    opportunity(report)
    cost_latency(report)


if __name__ == "__main__":
    sys.exit(main())
