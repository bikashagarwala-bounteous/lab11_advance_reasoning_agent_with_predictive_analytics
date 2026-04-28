from datetime import datetime
from pydantic import BaseModel


class AlertRecord(BaseModel):
    id: int
    timestamp: datetime
    metric: str
    value: float
    threshold: float
    severity: str
    message: str
    anomaly_type: str

    class Config:
        from_attributes = True


class PrescriptiveAction(BaseModel):
    priority: str
    action: str
    reason: str
    expected_impact: str