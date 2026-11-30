"""Demand forecasting: Holt-Winters (statsmodels) with rolling-origin backtesting.

Pure functions with no Django dependencies, so they can be tested in isolation.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.holtwinters import ExponentialSmoothing

SEASONAL_PERIOD = 7  # weekly seasonality on daily data

Forecaster = Callable[[Sequence[float], int], np.ndarray]


def holt_winters_forecast(series: Sequence[float], horizon: int, period: int = SEASONAL_PERIOD) -> np.ndarray:
    """Fit an additive Holt-Winters model (parameters estimated by MLE) and forecast `horizon` steps."""
    y = np.asarray(series, dtype=float)
    if len(y) < 2 * period:
        raise ValueError(f"Need at least {2 * period} observations, got {len(y)}")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        model = ExponentialSmoothing(
            y,
            trend="add",
            seasonal="add",
            seasonal_periods=period,
            initialization_method="estimated",
        ).fit(optimized=True)
    return np.clip(model.forecast(horizon), 0, None)


def seasonal_naive_forecast(series: Sequence[float], horizon: int, period: int = SEASONAL_PERIOD) -> np.ndarray:
    """Baseline: repeat the last observed season (e.g. same weekday last week)."""
    y = np.asarray(series, dtype=float)
    last_season = y[-period:]
    return np.array([last_season[h % period] for h in range(horizon)])


def mape(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Mean absolute percentage error, in percent. Zero actuals are skipped."""
    a = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    mask = a != 0
    if not mask.any():
        raise ValueError("MAPE is undefined when all actual values are zero")
    return float(np.mean(np.abs((a[mask] - p[mask]) / a[mask])) * 100)


@dataclass(frozen=True)
class BacktestResult:
    mape: float
    folds: int
    horizon: int


def backtest(
    series: Sequence[float],
    forecaster: Forecaster,
    horizon: int = 7,
    folds: int = 4,
) -> BacktestResult:
    """Rolling-origin evaluation.

    For each fold, the model is trained on all data before the cut-off and scored
    on the next `horizon` days. Folds step back `horizon` days at a time, so the
    test windows do not overlap. Returns the average MAPE across folds.
    """
    y = np.asarray(series, dtype=float)
    if len(y) < horizon * folds + 2 * SEASONAL_PERIOD:
        raise ValueError("Series too short for the requested backtest")
    scores = []
    for k in range(folds, 0, -1):
        cut = len(y) - k * horizon
        prediction = forecaster(y[:cut], horizon)
        scores.append(mape(y[cut : cut + horizon], prediction))
    return BacktestResult(mape=float(np.mean(scores)), folds=folds, horizon=horizon)
