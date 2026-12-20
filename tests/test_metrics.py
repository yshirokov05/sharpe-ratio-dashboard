"""Checks that the math gives the answers we can work out by hand."""
import numpy as np
import pandas as pd
import pytest

from sharpe_dashboard import metrics
from sharpe_dashboard.data import demo_prices


def test_daily_returns():
    prices = pd.Series([100.0, 110.0, 99.0])
    assert metrics.daily_returns(prices).tolist() == pytest.approx([0.10, -0.10])


def test_max_drawdown_known_path():
    # 100 -> 120 -> 90 -> 110: the worst drop is 120 down to 90, which is -25%.
    returns = metrics.daily_returns(pd.Series([100.0, 120.0, 90.0, 110.0]))
    assert metrics.max_drawdown(returns) == pytest.approx(-0.25)


def test_drawdown_counts_the_starting_dollar():
    # Falling on day one is already a drawdown from the $1 we started with.
    returns = pd.Series([-0.10, 0.05])
    assert metrics.drawdown_series(returns).iloc[0] == pytest.approx(-0.10)


def test_annualized_return_of_steady_growth():
    returns = pd.Series([0.001] * 252)  # one year of +0.1% a day
    assert metrics.annualized_return(returns) == pytest.approx(1.001**252 - 1)


def test_sharpe_matches_formula():
    returns = pd.Series([0.01, -0.005, 0.02, 0.0, -0.01])
    expected = returns.mean() / returns.std() * np.sqrt(252)
    assert metrics.sharpe_ratio(returns, risk_free=0.0) == pytest.approx(expected)


def test_sortino_ignores_up_days():
    # Same down days, bigger up days: Sortino's bottom half doesn't change.
    calm = pd.Series([0.01, -0.01, 0.01, -0.01])
    spiky = pd.Series([0.03, -0.01, 0.03, -0.01])
    down_calm = np.sqrt((calm.clip(upper=0) ** 2).mean())
    down_spiky = np.sqrt((spiky.clip(upper=0) ** 2).mean())
    assert down_calm == down_spiky
    assert metrics.sortino_ratio(spiky) > metrics.sortino_ratio(calm)


def test_risk_free_lowers_sharpe():
    returns = metrics.daily_returns(demo_prices(["A"]))["A"]
    assert metrics.sharpe_ratio(returns, 0.05) < metrics.sharpe_ratio(returns, 0.0)


def test_summary_table_is_ranked_by_sharpe():
    returns = metrics.daily_returns(demo_prices(["A", "B", "C", "D"]))
    table = metrics.summary_table(returns, 0.04)
    assert list(table["Rank"]) == [1, 2, 3, 4]
    assert table["Sharpe"].is_monotonic_decreasing
    assert (table["Max Drawdown"] <= 0).all()
