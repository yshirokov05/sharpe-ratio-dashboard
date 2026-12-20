"""The math. Every function takes daily returns (a Series for one ticker or a
DataFrame with one column per ticker) and works on either."""
import numpy as np
import pandas as pd

TRADING_DAYS = 252  # trading days in a year, used to annualize daily numbers


def daily_returns(prices):
    """Percent change from one day's close to the next."""
    return prices.pct_change().dropna(how="all")


def daily_risk_free(annual_rate):
    """Turn a yearly risk-free rate (like 0.04 for 4%) into its daily equivalent."""
    return (1 + annual_rate) ** (1 / TRADING_DAYS) - 1


def annualized_return(returns):
    """Compound annual growth rate (CAGR): the steady yearly return that would
    have turned $1 into the same ending amount."""
    growth = (1 + returns).prod()
    years = len(returns) / TRADING_DAYS
    return growth ** (1 / years) - 1


def annualized_volatility(returns):
    """Standard deviation of daily returns, scaled to a year by sqrt(252)."""
    return returns.std() * np.sqrt(TRADING_DAYS)


def sharpe_ratio(returns, risk_free=0.0):
    """Average excess return divided by its volatility, annualized.
    'Excess' means the return above what cash (the risk-free rate) would pay."""
    excess = returns - daily_risk_free(risk_free)
    return excess.mean() / excess.std() * np.sqrt(TRADING_DAYS)


def sortino_ratio(returns, risk_free=0.0):
    """Like Sharpe, but only counts downside volatility (days below the
    risk-free rate). Big up days are not punished as 'risk'."""
    excess = returns - daily_risk_free(risk_free)
    downside_deviation = np.sqrt((excess.clip(upper=0) ** 2).mean())
    return excess.mean() / downside_deviation * np.sqrt(TRADING_DAYS)


def growth_of_one_dollar(returns):
    """What $1 invested on the first day would be worth on each later day."""
    return (1 + returns).cumprod()


def drawdown_series(returns):
    """How far below its previous peak the investment is on each day (0 to -1)."""
    wealth = growth_of_one_dollar(returns)
    peak = np.maximum(wealth.cummax(), 1.0)  # the starting $1 counts as a peak too
    return wealth / peak - 1


def max_drawdown(returns):
    """The worst peak-to-trough drop over the whole period (e.g. -0.34 = -34%)."""
    return drawdown_series(returns).min()


def rolling_sharpe(returns, window=TRADING_DAYS, risk_free=0.0):
    """Sharpe ratio measured over a moving window (default: the past year),
    which shows whether risk-adjusted performance was steady or came in bursts."""
    excess = returns - daily_risk_free(risk_free)
    rolling = excess.rolling(window)
    return (rolling.mean() / rolling.std() * np.sqrt(TRADING_DAYS)).dropna(how="all")


def summary_table(returns, risk_free=0.0):
    """One row per ticker with every metric, ranked best Sharpe first."""
    table = pd.DataFrame({
        "CAGR": annualized_return(returns),
        "Volatility": annualized_volatility(returns),
        "Sharpe": sharpe_ratio(returns, risk_free),
        "Sortino": sortino_ratio(returns, risk_free),
        "Max Drawdown": max_drawdown(returns),
    })
    table = table.sort_values("Sharpe", ascending=False)
    table.insert(0, "Rank", range(1, len(table) + 1))
    table.index.name = "Ticker"
    return table
