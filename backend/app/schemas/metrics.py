from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class MetricInput(BaseModel):
    response_time_ms: float = Field(..., ge=0)
    user_satisfaction: float = Field(..., ge=1, le=5)
    resolution_rate: float = Field(..., ge=0, le=1)
    escalation_rate: float = Field(..., ge=0, le=1)
    active_sessions: int = Field(..., ge=0)
    messages_per_session: float = Field(..., ge=0)


class MetricRecord(MetricInput):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class ForecastPoint(BaseModel):
    ds: str
    yhat: float
    yhat_lower: float
    yhat_upper: float


class ForecastResponse(BaseModel):
    metric: str
    forecast: list[ForecastPoint]
    trend: str
    insight: str


class DashboardMetrics(BaseModel):
    latest: Optional[MetricRecord]
    avg_response_time: float
    avg_satisfaction: float
    avg_resolution_rate: float
    avg_escalation_rate: float
    total_records: int