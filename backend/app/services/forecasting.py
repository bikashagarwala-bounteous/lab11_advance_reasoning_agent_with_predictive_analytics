import asyncio
import pandas as pd
import numpy as np
from prophet import Prophet
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models import MetricEntry
from app.schemas.metrics import ForecastPoint, ForecastResponse
from app.core.logging import logger

METRIC_COLUMNS = [
    "response_time_ms",
    "user_satisfaction",
    "resolution_rate",
    "escalation_rate",
    "active_sessions",
    "messages_per_session",
]

METRIC_LABELS = {
    "response_time_ms": "Response Time (ms)",
    "user_satisfaction": "User Satisfaction",
    "resolution_rate": "Resolution Rate",
    "escalation_rate": "Escalation Rate",
    "active_sessions": "Active Sessions",
    "messages_per_session": "Messages Per Session",
}


def _run_prophet(df: pd.DataFrame, periods: int = 7) -> pd.DataFrame:
    model = Prophet(
        daily_seasonality=False,
        weekly_seasonality=True,
        yearly_seasonality=False,
        interval_width=0.8,
        changepoint_prior_scale=0.05,
    )
    model.fit(df)
    future = model.make_future_dataframe(periods=periods, freq="D")
    forecast = model.predict(future)
    return forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(periods)


def _determine_trend(forecast_df: pd.DataFrame) -> str:
    first = forecast_df["yhat"].iloc[0]
    last = forecast_df["yhat"].iloc[-1]
    change = ((last - first) / abs(first)) * 100 if first != 0 else 0
    if change > 5:
        return "increasing"
    elif change < -5:
        return "decreasing"
    return "stable"


def _generate_insight(metric: str, trend: str, avg_val: float) -> str:
    insights = {
        "response_time_ms": {
            "increasing": f"Response time trending up to ~{avg_val:.0f}ms. Consider scaling infrastructure.",
            "decreasing": f"Response time improving (~{avg_val:.0f}ms). Optimizations are working.",
            "stable": f"Response time stable at ~{avg_val:.0f}ms. No immediate action needed.",
        },
        "user_satisfaction": {
            "increasing": f"User satisfaction rising to ~{avg_val:.2f}/5. Keep up what's working.",
            "decreasing": f"Satisfaction dropping (~{avg_val:.2f}/5). Review recent bot changes.",
            "stable": f"Satisfaction holding at ~{avg_val:.2f}/5. Moderate performance.",
        },
        "escalation_rate": {
            "increasing": f"Escalation rate climbing to ~{avg_val:.1%}. Bot may need retraining.",
            "decreasing": f"Escalation rate falling (~{avg_val:.1%}). Bot handling more queries.",
            "stable": f"Escalation rate steady at ~{avg_val:.1%}.",
        },
    }
    default = {
        "increasing": f"{METRIC_LABELS.get(metric, metric)} trending upward (~{avg_val:.2f}).",
        "decreasing": f"{METRIC_LABELS.get(metric, metric)} trending downward (~{avg_val:.2f}).",
        "stable": f"{METRIC_LABELS.get(metric, metric)} stable at ~{avg_val:.2f}.",
    }
    return insights.get(metric, default).get(trend, "")


async def forecast_metric(metric: str, db: AsyncSession, periods: int = 7) -> ForecastResponse:
    result = await db.execute(
        select(MetricEntry).order_by(MetricEntry.timestamp)
    )
    records = result.scalars().all()

    if len(records) < 10:
        raise ValueError("Not enough data for forecasting. Need at least 10 records.")

    df = pd.DataFrame(
        [{"ds": r.timestamp, "y": getattr(r, metric)} for r in records]
    )
    df["ds"] = pd.to_datetime(df["ds"]).dt.tz_localize(None)

    loop = asyncio.get_event_loop()
    forecast_df = await loop.run_in_executor(None, _run_prophet, df, periods)

    trend = _determine_trend(forecast_df)
    avg_val = forecast_df["yhat"].mean()
    insight = _generate_insight(metric, trend, avg_val)

    points = [
        ForecastPoint(
            ds=row["ds"].strftime("%Y-%m-%d"),
            yhat=round(row["yhat"], 4),
            yhat_lower=round(row["yhat_lower"], 4),
            yhat_upper=round(row["yhat_upper"], 4),
        )
        for _, row in forecast_df.iterrows()
    ]

    logger.info(f"Forecast complete for {metric}: trend={trend}")
    return ForecastResponse(metric=metric, forecast=points, trend=trend, insight=insight)