"""Interactive charts for the Streamlit app, built with Altair (it ships with
Streamlit, so there's nothing extra to install). Hover any line to read exact values.
make_charts.py still uses the matplotlib versions in charts.py for the README images."""
import altair as alt
import pandas as pd

from . import metrics

SLATE = "#5B6578"
BENCHMARK_COLOR = "#8A93A6"
PALETTE = ["#3355B5", "#D07A1E", "#13896F", "#B83E6B", "#6B4FC8", "#7A8B2E", "#2E8FB8", "#8C5A3C"]


def colors_for(tickers, benchmark=None):
    """Each ticker keeps one color on every chart; the benchmark is always gray."""
    colors, slot = {}, 0
    for t in tickers:
        if t == benchmark:
            colors[t] = BENCHMARK_COLOR
        else:
            colors[t] = PALETTE[slot % len(PALETTE)]
            slot += 1
    return colors


def _scale(colors):
    return alt.Scale(domain=list(colors), range=list(colors.values()))


def _long(frame, value_name):
    out = frame.copy()
    out.index.name = "Date"
    return out.reset_index().melt("Date", var_name="Ticker", value_name=value_name).dropna()


def _lines(frame, colors, benchmark, value_name, axis_format, log=False, zero_line=False):
    """One line per ticker. Hovering shows every ticker's value on that date."""
    data = _long(frame, value_name)
    hover = alt.selection_point(fields=["Date"], nearest=True, on="pointerover", empty=False)
    if log:  # ticks at $0.10, $0.20, $0.50, $1, $2, $5, $10... like a log chart on paper
        axis = alt.Axis(values=[m * 10.0 ** e for e in range(-2, 4) for m in (1, 2, 5)],
                        labelExpr="datum.value >= 1 ? '$' + format(datum.value, ',.0f')"
                                  " : '$' + format(datum.value, '.2f')")
        scale = alt.Scale(type="log")
    else:
        axis, scale = alt.Axis(format=axis_format), alt.Scale(zero=False)
    y = alt.Y(f"{value_name}:Q", title=None, axis=axis, scale=scale)
    base = alt.Chart(data).encode(x=alt.X("Date:T", title=None, axis=alt.Axis(format="%Y", tickCount="year")))
    lines = base.mark_line(strokeWidth=2).encode(
        y=y, color=alt.Color("Ticker:N", scale=_scale(colors), legend=alt.Legend(orient="top", title=None)),
        strokeDash=alt.condition(alt.datum.Ticker == (benchmark or ""), alt.value([5, 4]), alt.value([1, 0])),
    )
    points = lines.mark_point(filled=True, size=50).encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0)))
    rule = base.mark_rule(color=SLATE, strokeWidth=1).encode(
        opacity=alt.condition(hover, alt.value(0.5), alt.value(0)),
        tooltip=[alt.Tooltip("Date:T", format="%b %d, %Y")] + [
            alt.Tooltip(f"{t}:Q", format=axis_format) for t in frame.columns],
    ).transform_pivot("Ticker", value=value_name, groupby=["Date"]).add_params(hover)
    layers = [lines, points, rule]
    if zero_line:
        layers.insert(0, alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=SLATE, opacity=0.6).encode(y="y:Q"))
    return alt.layer(*layers).properties(height=380, padding={"left": 12, "top": 4, "right": 8, "bottom": 4})


def growth_chart(returns, colors, benchmark=None):
    return _lines(metrics.growth_of_one_dollar(returns), colors, benchmark, "Value of $1", "$,.2f", log=True)


def drawdown_chart(returns, colors, benchmark=None):
    return _lines(metrics.drawdown_series(returns), colors, benchmark, "Drawdown", ".0%")


def rolling_sharpe_chart(returns, colors, benchmark=None, risk_free=0.0, window=252):
    return _lines(metrics.rolling_sharpe(returns, window, risk_free), colors, benchmark,
                  "Rolling Sharpe", ".2f", zero_line=True)


def ratio_chart(table, colors, column):
    """Horizontal bars, best at the top, with the value printed at the end of each bar."""
    data = table[[column]].reset_index(names="Ticker")
    low, high = min(0.0, float(data[column].min())), max(0.0, float(data[column].max()))
    room = (high - low) * 0.15 or 0.1  # space at both ends for the value labels
    order = list(table.sort_values(column, ascending=False).index)
    base = alt.Chart(data).encode(
        y=alt.Y("Ticker:N", sort=order, title=None, axis=alt.Axis(labelFontSize=12, ticks=False, domain=False)),
        x=alt.X(f"{column}:Q", title=None, axis=alt.Axis(format=".1f", tickCount=6),
                scale=alt.Scale(domain=[low - (room if low < 0 else 0), high + room], nice=False)),
    )
    bars = base.mark_bar(cornerRadiusEnd=3, height=18).encode(
        color=alt.Color("Ticker:N", scale=_scale(colors), legend=None),
        tooltip=["Ticker", alt.Tooltip(f"{column}:Q", format=".2f")])
    # Value at the outer end of each bar: right of positive bars, left of negative ones.
    text = alt.Text(f"{column}:Q", format=".2f")
    labels = (base.mark_text(align="left", dx=5, fontSize=12, color="#172033").encode(text=text)
              .transform_filter(f"datum['{column}'] >= 0")
              + base.mark_text(align="right", dx=-5, fontSize=12, color="#172033").encode(text=text)
              .transform_filter(f"datum['{column}'] < 0"))
    return (bars + labels).properties(height=34 * len(data) + 20, title=f"{column} ratio")
