"""Interactive version of the dashboard. Run it with:
    streamlit run app.py
"""
from datetime import date

import streamlit as st

from sharpe_dashboard import charts, metrics
from sharpe_dashboard.data import demo_prices, load_prices

st.set_page_config(page_title="Sharpe Ratio Dashboard", layout="wide")
st.title("Sharpe Ratio Dashboard")
st.caption("Which stocks paid you the most for the risk you took? Smooth, steady returns beat raw hype over the long run.")

with st.sidebar:
    st.header("Settings")
    tickers_text = st.text_input("Tickers (comma separated)", "AAPL, MSFT, NVDA, JPM, KO")
    benchmark = st.text_input("Benchmark", "SPY").strip().upper() or None
    start = st.date_input("Start date", date(2019, 1, 1))
    rf = st.slider("Risk-free rate (yearly)", 0.0, 0.08, 0.04, 0.0025, format="%.4f")
    window = st.slider("Rolling window (trading days)", 63, 504, 252, 21)
    demo = st.checkbox("Use simulated demo prices (offline)", value=False)

tickers = [t.strip().upper() for t in tickers_text.split(",") if t.strip()]
if benchmark and benchmark not in tickers:
    tickers.append(benchmark)
if len(tickers) < 1:
    st.warning("Enter at least one ticker.")
    st.stop()


@st.cache_data(show_spinner="Downloading prices...")
def get_prices(tickers, start, demo):
    if demo:
        return demo_prices(list(tickers), start=str(start))
    return load_prices(list(tickers), start=str(start))


try:
    prices = get_prices(tuple(tickers), start, demo)
except Exception as err:  # bad ticker, no internet, etc.
    st.error(f"Could not load prices: {err}")
    st.stop()

if demo:
    st.info("Showing SIMULATED prices, not real market data.")

returns = metrics.daily_returns(prices)
table = metrics.summary_table(returns, rf)
colors = charts.colors_for(tickers, benchmark)

best = table.index[0]
c1, c2, c3 = st.columns(3)
c1.metric("Best Sharpe", best, f"{table.loc[best, 'Sharpe']:.2f}")
c2.metric("Best Sortino", table["Sortino"].idxmax(), f"{table['Sortino'].max():.2f}")
c3.metric("Smallest max drawdown", table["Max Drawdown"].idxmax(), f"{table['Max Drawdown'].max():.1%}")

st.subheader("Ranking")
st.dataframe(
    table.style.format({"CAGR": "{:.1%}", "Volatility": "{:.1%}", "Sharpe": "{:.2f}",
                        "Sortino": "{:.2f}", "Max Drawdown": "{:.1%}"}),
    width="stretch",
)
st.caption(f"{returns.index[0].date()} to {returns.index[-1].date()}, {len(returns)} trading days.")

tab1, tab2, tab3, tab4 = st.tabs(["Sharpe & Sortino", "Growth of $1", "Drawdowns", "Rolling Sharpe"])
with tab1:
    st.pyplot(charts.ratio_bar_chart(table, colors), clear_figure=True)
with tab2:
    st.pyplot(charts.growth_chart(returns, colors, benchmark), clear_figure=True)
with tab3:
    st.pyplot(charts.drawdown_chart(returns, colors, benchmark), clear_figure=True)
with tab4:
    if len(returns) > window:
        st.pyplot(charts.rolling_sharpe_chart(returns, colors, benchmark, rf, window), clear_figure=True)
    else:
        st.write("Not enough history for this window. Pick an earlier start date.")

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
