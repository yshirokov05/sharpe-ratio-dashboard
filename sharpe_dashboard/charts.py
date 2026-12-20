"""Charts, built with matplotlib. The same figures are saved as PNGs by
make_charts.py and shown in the Streamlit app."""
import matplotlib

matplotlib.use("Agg")  # draw without needing a screen
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import LogLocator, PercentFormatter

from . import metrics

# A colorblind-checked palette, used in this fixed order. Each ticker keeps
# its color across all charts. The benchmark is always gray.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BENCHMARK_COLOR = "#8a8a8a"
TEXT = "#191919"
MUTED = "#666666"


def colors_for(tickers, benchmark=None):
    """Map each ticker to a color, in the order the tickers were given."""
    colors, slot = {}, 0
    for t in tickers:
        if t == benchmark:
            colors[t] = BENCHMARK_COLOR
        else:
            colors[t] = PALETTE[slot % len(PALETTE)]
            slot += 1
    return colors


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=13, color=TEXT, pad=12)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#cccccc")
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def _lines(ax, frame, colors, benchmark):
    """Draw one line per column and label each line at its right end."""
    for col in frame.columns:
        is_bench = col == benchmark
        ax.plot(frame.index, frame[col], color=colors[col], linewidth=2 if not is_bench else 1.6,
                linestyle="--" if is_bench else "-", label=col + (" (benchmark)" if is_bench else ""))
    # Legend under the chart, so it never covers the lines.
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.08),
              ncol=min(len(frame.columns), 6))
    _end_labels(ax, frame)


def _end_labels(ax, frame):
    """Name each line at its right end, nudging labels apart so they don't overlap."""
    last = frame.iloc[-1].dropna().sort_values()
    log = ax.get_yscale() == "log"
    to_axis = np.log10 if log else (lambda v: v)        # work in the axis's own spacing
    from_axis = (lambda v: 10 ** v) if log else (lambda v: v)
    low, high = to_axis(np.array(ax.get_ylim()))
    gap = (high - low) * 0.04  # minimum space between two labels
    positions = []
    for value in to_axis(last.values):
        positions.append(value if not positions else max(value, positions[-1] + gap))
    for name, y in zip(last.index, from_axis(np.array(positions))):
        ax.annotate(name, (frame.index[-1], y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8, color=TEXT, annotation_clip=False)


def growth_chart(returns, colors, benchmark=None):
    fig, ax = plt.subplots(figsize=(10, 5))
    # Log scale: equal steps on the axis are equal percentage gains, so a stock that
    # went up 40x doesn't flatten everything else into a line at the bottom.
    ax.set_yscale("log")
    _lines(ax, metrics.growth_of_one_dollar(returns), colors, benchmark)
    ax.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}" if v >= 1 else f"${v:,.2f}")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))  # ticks at $1, $2, $5, $10...
    ax.yaxis.set_minor_formatter(lambda v, _: "")
    _style(ax, "Growth of $1 (log scale)")
    fig.tight_layout()
    return fig


def drawdown_chart(returns, colors, benchmark=None):
    fig, ax = plt.subplots(figsize=(10, 5))
    _lines(ax, metrics.drawdown_series(returns), colors, benchmark)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    _style(ax, "Drawdown: distance below the previous peak")
    fig.tight_layout()
    return fig


def rolling_sharpe_chart(returns, colors, benchmark=None, risk_free=0.0, window=252):
    fig, ax = plt.subplots(figsize=(10, 5))
    _lines(ax, metrics.rolling_sharpe(returns, window, risk_free), colors, benchmark)
    ax.axhline(0, color="#999999", linewidth=1)
    _style(ax, f"Rolling Sharpe ratio ({window}-day window)")
    fig.tight_layout()
    return fig


def ratio_bar_chart(table, colors):
    """Side-by-side Sharpe and Sortino bars, best ticker at the top."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 0.5 * len(table) + 1.8), sharey=True)
    order = table.index[::-1]  # barh draws bottom-up, so reverse to put rank 1 on top
    for ax, col in zip(axes, ["Sharpe", "Sortino"]):
        values = table.loc[order, col]
        ax.barh(order, values, color=[colors[t] for t in order], height=0.6)
        for y, v in enumerate(values):
            ax.annotate(f"{v:.2f}", (v, y), xytext=(4 if v >= 0 else -4, 0), textcoords="offset points",
                        va="center", ha="left" if v >= 0 else "right", fontsize=8, color=TEXT)
        ax.axvline(0, color="#999999", linewidth=1)
        ax.margins(x=0.18)  # room for the value labels on both sides
        _style(ax, f"{col} ratio")
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color="#e6e6e6", linewidth=0.8)
    fig.tight_layout()
    return fig
