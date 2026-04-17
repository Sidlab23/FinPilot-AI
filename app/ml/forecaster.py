"""
Spending forecast module.
Baseline: weighted moving average over last N months.
Advanced: XGBoost regressor with lag features (enabled when enough data exists).
"""
from datetime import date
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.llm import ForecastResult
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

MIN_MONTHS_FOR_ML = 4  # require at least this many data points for XGBoost


async def forecast_monthly_spend(db: AsyncSession) -> list[ForecastResult]:
    """
    Returns predictions for the next N months (configured via FORECAST_HORIZON_MONTHS).
    Chooses XGBoost when sufficient history exists, otherwise falls back to WMA.
    """
    repo = TransactionRepository(db)
    history = await repo.get_monthly_expense_totals()

    if len(history) < 2:
        return _empty_forecast()

    totals = [row["total"] for row in history]
    years_months = [(row["year"], row["month"]) for row in history]

    horizon = settings.forecast_horizon_months

    if len(totals) >= MIN_MONTHS_FOR_ML:
        predictions, method = _xgboost_forecast(totals, horizon)
    else:
        predictions, method = _wma_forecast(totals, horizon)

    last_year, last_month = years_months[-1]
    results: list[ForecastResult] = []
    for i, pred in enumerate(predictions):
        month = last_month + i + 1
        year = last_year
        while month > 12:
            month -= 12
            year += 1
        results.append(
            ForecastResult(
                month=month,
                year=year,
                predicted_spend=round(max(pred, 0), 2),
                confidence_note=_confidence_note(method, len(totals)),
                method=method,
            )
        )

    logger.info("forecast_complete", method=method, horizon=horizon)
    return results


def _wma_forecast(totals: list[float], horizon: int) -> tuple[list[float], str]:
    """Weighted moving average — recent months weighted higher."""
    n = min(3, len(totals))
    window = totals[-n:]
    weights = np.arange(1, n + 1, dtype=float)
    weights /= weights.sum()
    wma = float(np.dot(weights, window))
    return [wma] * horizon, "weighted_moving_average"


def _xgboost_forecast(totals: list[float], horizon: int) -> tuple[list[float], str]:
    """XGBoost with lag-1, lag-2, lag-3 features."""
    try:
        from xgboost import XGBRegressor
    except ImportError:
        return _wma_forecast(totals, horizon)

    lags = 3
    X, y = [], []
    for i in range(lags, len(totals)):
        X.append(totals[i - lags: i])
        y.append(totals[i])

    if len(X) < 2:
        return _wma_forecast(totals, horizon)

    model = XGBRegressor(n_estimators=50, max_depth=3, random_state=42, verbosity=0)
    model.fit(X, y)

    predictions = []
    history = list(totals)
    for _ in range(horizon):
        feat = [history[-lags:]]
        pred = float(model.predict(feat)[0])
        predictions.append(pred)
        history.append(pred)

    return predictions, "xgboost_lag3"


def _empty_forecast() -> list[ForecastResult]:
    today = date.today()
    return [
        ForecastResult(
            month=today.month,
            year=today.year,
            predicted_spend=0.0,
            confidence_note="Insufficient historical data for forecasting. Add more transactions.",
            method="none",
        )
    ]


def _confidence_note(method: str, n_months: int) -> str:
    if method == "none":
        return "No data available."
    if method == "weighted_moving_average":
        return f"WMA based on {n_months} month(s). Accuracy improves with more data."
    return f"XGBoost model trained on {n_months} months. Moderate confidence."
