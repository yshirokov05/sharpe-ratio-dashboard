"""Interactive version of the dashboard. Run it with:
    streamlit run app.py
"""
from datetime import date

import streamlit as st

import ui
from sharpe_dashboard import interactive, metrics
from sharpe_dashboard.data import demo_prices, load_prices

ui.setup("sharpe", accent="#9A6408")

with st.sidebar:
    st.header("Settings")
    tickers_text = st.text_input("Tickers (comma separated)", "AAPL, MSFT, NVDA, JPM, KO")
    benchmark = st.text_input("Benchmark", "SPY").strip().upper() or None
    start = st.date_input("Start date", date(2019, 1, 1))
    rf = st.slider("Risk-free rate (yearly)", 0.0, 0.08, 0.04, 0.0025, format="%.4f",
                   help="What cash would have paid. Only the return above this counts.")
    window = st.slider("Rolling window (trading days)", 63, 504, 252, 21)
    demo = st.toggle("Use simulated demo prices", value=False,
                     help="Works offline. These are made-up prices, not market data.")
ui.sidebar_footer("sharpe")

tickers = [t.strip().upper() for t in tickers_text.split(",") if t.strip()]
if benchmark and benchmark not in tickers:
    tickers.append(benchmark)
if len(tickers) < 1:
    st.info("Add at least one ticker in the sidebar to see the ranking.")
    st.stop()


@st.cache_data(show_spinner="Downloading prices...")
def get_prices(tickers, start, demo):
    if demo:
        return demo_prices(list(tickers), start=str(start))
    return load_prices(list(tickers), start=str(start))


try:
    prices = get_prices(tuple(tickers), start, demo)
except Exception as err:  # bad ticker, no internet, etc.
    st.error(f"Couldn't load prices: {err}. Check the tickers, or turn on demo prices in the sidebar.")
    st.stop()

returns = metrics.daily_returns(prices)
table = metrics.summary_table(returns, rf)
colors = interactive.colors_for(tickers, benchmark)
# The headline numbers are about the stocks you picked; the benchmark is the yardstick.
picks = table.drop(index=benchmark) if benchmark in table.index and len(table) > 1 else table
best = picks["Sharpe"].idxmax()
period = f"{returns.index[0]:%b %Y} to {returns.index[-1]:%b %Y}"

# The answer first, in one sentence.
sentence = (f"From {period}, {ui.bold(best)} paid the most for the risk it carried, "
            f"with a Sharpe ratio of {ui.bold(format(picks.loc[best, 'Sharpe'], '.2f'))}")
if benchmark in table.index and benchmark != best:
    bench = table.loc[benchmark, "Sharpe"]
    sentence += f", {'ahead of' if picks.loc[best, 'Sharpe'] >= bench else 'still behind'} {benchmark} at {bench:.2f}"
ui.answer(sentence + ".",
          note="Simulated demo prices, not real market data." if demo else
          "Sharpe ratio: yearly return above cash, divided by how much the price swung.")


def card(column, label, ticker, value, description, help=None):
    column.metric(label, ticker, value, delta_color="off", delta_arrow="off",
                  delta_description=description, border=True, help=help)


c1, c2, c3, c4 = st.columns(4)
card(c1, "Best Sharpe", best, f"{picks.loc[best, 'Sharpe']:.2f}", "Sharpe ratio")
card(c2, "Best Sortino", picks["Sortino"].idxmax(), f"{picks['Sortino'].max():.2f}", "Sortino ratio",
     help="Like Sharpe, but only the down days count as risk.")
card(c3, "Fastest growth", picks["CAGR"].idxmax(), f"{picks['CAGR'].max():.1%}", "a year (CAGR)")
card(c4, "Smallest drawdown", picks["Max Drawdown"].idxmax(), f"{picks['Max Drawdown'].max():.1%}",
     "worst fall", help="The biggest fall from a previous high to a later low.")

with st.container(border=True):
    tab1, tab2, tab3, tab4 = st.tabs(["Sharpe & Sortino", "Growth of $1", "Drawdowns", "Rolling Sharpe"])
    with tab1:
        left, right = st.columns(2)
        left.altair_chart(interactive.ratio_chart(table, colors, "Sharpe"))
        right.altair_chart(interactive.ratio_chart(table, colors, "Sortino"))
    with tab2:
        ui.note("Log scale: equal steps on the axis are equal percentage gains. Hover to compare.")
        st.altair_chart(interactive.growth_chart(returns, colors, benchmark))
    with tab3:
        ui.note("How far each stock sat below its previous high. Shallow and short is better.")
        st.altair_chart(interactive.drawdown_chart(returns, colors, benchmark))
    with tab4:
        if len(returns) > window:
            ui.note(f"Sharpe ratio over the trailing {window} trading days. Above zero beat cash.")
            st.altair_chart(interactive.rolling_sharpe_chart(returns, colors, benchmark, rf, window))
        else:
            st.info("Not enough history for this window. Pick an earlier start date or a shorter window.")

st.subheader("Full ranking")
st.dataframe(
    table, width="stretch",
    column_config={
        "_index": st.column_config.TextColumn("Ticker"),
        "CAGR": st.column_config.NumberColumn("Yearly growth (CAGR)", format="percent"),
        "Volatility": st.column_config.NumberColumn(format="percent"),
        "Sharpe": st.column_config.ProgressColumn(
            format="%.2f", min_value=min(0.0, float(table["Sharpe"].min())),
            max_value=max(0.01, float(table["Sharpe"].max()))),
        "Sortino": st.column_config.NumberColumn(format="%.2f"),
        "Max Drawdown": st.column_config.NumberColumn(format="percent"),
    },
)
st.caption(f"{returns.index[0].date()} to {returns.index[-1].date()}, {len(returns):,} trading days. "
           "Prices are adjusted for dividends and splits.")

with st.expander("How the numbers are calculated"):
    st.markdown(
        """
- **Daily return**: today's close divided by yesterday's close, minus 1.
- **Sharpe ratio**: average daily return above the risk-free rate, divided by the
  standard deviation of those returns, times sqrt(252) to make it yearly.
- **Sortino ratio**: same top half, but the bottom only counts the bad days
  (returns below the risk-free rate), so big up days aren't treated as risk.
- **Max drawdown**: the biggest drop from a previous high to a later low.
- **CAGR**: the steady yearly growth rate that gives the same ending value.
"""
    )
