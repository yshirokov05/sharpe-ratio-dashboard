"""Compute the metrics for a list of tickers and save the charts as PNG files.

Examples:
    python make_charts.py
    python make_charts.py --tickers AAPL MSFT NVDA --start 2018-01-01 --rf 0.04
    python make_charts.py --demo        # offline, with simulated prices
"""
import argparse
from pathlib import Path

import pandas as pd

from sharpe_dashboard import charts, metrics
from sharpe_dashboard.data import demo_prices, load_prices

DEFAULT_TICKERS = ["AAPL", "MSFT", "NVDA", "JPM", "KO"]


def main():
    parser = argparse.ArgumentParser(description="Sharpe ratio dashboard: save charts and a results table.")
    parser.add_argument("--tickers", nargs="+", default=DEFAULT_TICKERS, help="tickers to compare")
    parser.add_argument("--benchmark", default="SPY", help="benchmark ticker (use 'none' to skip)")
    parser.add_argument("--start", default="2019-01-01", help="first date, YYYY-MM-DD")
    parser.add_argument("--end", default=None, help="last date, YYYY-MM-DD (default: today)")
    parser.add_argument("--rf", type=float, default=0.04, help="yearly risk-free rate, e.g. 0.04 for 4%%")
    parser.add_argument("--out", default="images", help="folder for the PNGs and results.csv")
    parser.add_argument("--demo", action="store_true", help="use simulated prices (no internet needed)")
    args = parser.parse_args()

    benchmark = None if args.benchmark.lower() == "none" else args.benchmark.upper()
    tickers = [t.upper() for t in args.tickers]
    if benchmark and benchmark not in tickers:
        tickers.append(benchmark)

    if args.demo:
        prices = demo_prices(tickers, start=args.start, end=args.end or "2024-12-31")
    else:
        prices = load_prices(tickers, start=args.start, end=args.end)

    returns = metrics.daily_returns(prices)
    table = metrics.summary_table(returns, args.rf)
    colors = charts.colors_for(tickers, benchmark)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "results.csv", float_format="%.4f")
    charts.growth_chart(returns, colors, benchmark).savefig(out / "growth.png", dpi=150)
    charts.drawdown_chart(returns, colors, benchmark).savefig(out / "drawdown.png", dpi=150)
    charts.rolling_sharpe_chart(returns, colors, benchmark, args.rf).savefig(out / "rolling_sharpe.png", dpi=150)
    charts.ratio_bar_chart(table, colors).savefig(out / "ratios.png", dpi=150)

    first, last = returns.index[0].date(), returns.index[-1].date()
    source = "SIMULATED demo prices" if args.demo else "Yahoo Finance prices"
    print(f"{source}, {first} to {last}, risk-free rate {args.rf:.1%}\n")
    shown = table.copy()
    for col in ["CAGR", "Volatility", "Max Drawdown"]:
        shown[col] = shown[col].map("{:.1%}".format)
    for col in ["Sharpe", "Sortino"]:
        shown[col] = shown[col].map("{:.2f}".format)
    with pd.option_context("display.width", 120):
        print(shown)
    print(f"\nSaved charts and results.csv to {out}/")


if __name__ == "__main__":
    main()
