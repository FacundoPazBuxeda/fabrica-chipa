import numpy as np
import pytest

from ia.forecasting import backtest, holt_winters_forecast, mape, seasonal_naive_forecast


def weekly_series(days=120, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(days)
    pattern = np.array([-6, -9, -7, -2, 8, 20, 12])
    return 90 + 0.2 * t + pattern[t % 7] + rng.normal(0, 3, days)


def test_mape():
    assert mape([100, 200], [110, 180]) == pytest.approx(10.0)


def test_mape_skips_zero_actuals():
    assert mape([0, 100], [5, 90]) == pytest.approx(10.0)


def test_seasonal_naive_repeats_last_week():
    series = list(range(14))
    assert list(seasonal_naive_forecast(series, 9)) == [7, 8, 9, 10, 11, 12, 13, 7, 8]


def test_holt_winters_forecast_shape_and_non_negative():
    forecast = holt_winters_forecast(weekly_series(), 14)
    assert forecast.shape == (14,)
    assert (forecast >= 0).all()


def test_holt_winters_needs_two_seasons():
    with pytest.raises(ValueError):
        holt_winters_forecast([1.0] * 10, 7)


def test_holt_winters_beats_seasonal_naive_on_trending_weekly_data():
    series = weekly_series()
    model = backtest(series, holt_winters_forecast, horizon=7, folds=4)
    baseline = backtest(series, seasonal_naive_forecast, horizon=7, folds=4)
    assert model.folds == 4
    assert model.mape < baseline.mape


def test_backtest_rejects_short_series():
    with pytest.raises(ValueError):
        backtest([1.0] * 20, seasonal_naive_forecast, horizon=7, folds=4)
