# Sharpe Ratio Dashboard

**[Open the live app](https://yshirokov-sharpe-ratio.streamlit.app)** (hosted free on Streamlit Community Cloud; it may take a few seconds to wake up)

Compares stocks on **risk-adjusted return**: not just how much each one went up, but how much it paid you for the bumps along the way. A stock that climbs steadily usually beats one that soars and crashes over the long run, and these numbers show it.

For each ticker it pulls daily prices, computes daily returns, and reports:

| Metric | What it tells you |
|---|---|
| **Sharpe ratio** | Return above cash (the risk-free rate) per unit of total volatility |
| **Sortino ratio** | Same idea, but only bad days count as risk |
| **Max drawdown** | The worst drop from a high to a later low |
| **CAGR** | The steady yearly growth rate that gives the same ending value |
| **Volatility** | How much returns swing, per year |

Tickers are ranked side by side and compared against a benchmark (SPY, the S&P 500 ETF). A rolling one-year Sharpe ratio shows whether performance was steady or came in bursts.

![Sharpe and Sortino ratios](images/ratios.png)
![Growth of $1](images/growth.png)
![Drawdowns](images/drawdown.png)
![Rolling Sharpe ratio](images/rolling_sharpe.png)

The full numbers behind these charts are in [`images/results.csv`](images/results.csv).

## How to run it

You need Python 3.10 or newer.

```bash
git clone https://github.com/yshirokov05/sharpe-ratio-dashboard.git
cd sharpe-ratio-dashboard
python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Interactive dashboard** (opens in your browser):

```bash
streamlit run app.py
```

**Save the charts and a results table** to the `images/` folder:

```bash
python make_charts.py
python make_charts.py --tickers AAPL MSFT NVDA GOOGL --start 2018-01-01 --rf 0.045
python make_charts.py --demo     # offline, with simulated prices
```

**Run the tests:**

```bash
pytest
```

## How it works

1. **Prices.** Daily closing prices adjusted for dividends and splits come from Yahoo Finance through the free [`yfinance`](https://github.com/ranaroussi/yfinance) library. Only days where every ticker traded are kept.
2. **Daily returns.** Today's close divided by yesterday's close, minus 1.
3. **Excess returns.** The yearly risk-free rate (default 4%) is turned into a daily rate and subtracted, so every ratio measures return *above* what cash would have paid.
4. **Sharpe ratio** = average daily excess return ÷ standard deviation of daily excess returns × √252. There are about 252 trading days in a year, and volatility grows with the square root of time, so √252 converts a daily ratio into a yearly one.
5. **Sortino ratio** = average daily excess return ÷ downside deviation × √252. Downside deviation only looks at days below the risk-free rate, so a stock isn't punished for big up days.
6. **Max drawdown.** Track the value of $1 invested on day one, keep a running peak, and measure how far below that peak each day is. The deepest point is the max drawdown.
7. **Rolling Sharpe.** The same Sharpe formula over a moving 252-day window.

All the math is in [`sharpe_dashboard/metrics.py`](sharpe_dashboard/metrics.py), and [`tests/test_metrics.py`](tests/test_metrics.py) checks it against answers worked out by hand.

## Project layout

```
app.py                    Streamlit dashboard
make_charts.py            command-line script that saves charts + results.csv
sharpe_dashboard/
    data.py               downloads prices (or makes simulated demo prices)
    metrics.py            returns, Sharpe, Sortino, drawdown, rolling Sharpe
    charts.py             matplotlib charts
tests/test_metrics.py     unit tests
.github/workflows/        runs the tests on every push; "Update charts" refreshes images/
```

## Limits worth knowing

- Sharpe treats upside and downside swings the same and assumes returns are roughly normal. Real returns have fatter tails, which is one reason Sortino and max drawdown are shown alongside it.
- Results depend on the time window. A stock can rank first over five years and last over one.
- Past performance doesn't predict future returns. This is an analysis tool, not investment advice.

## About this project

Built with the help of Claude (Anthropic's AI assistant) as a learning project in quantitative finance.
