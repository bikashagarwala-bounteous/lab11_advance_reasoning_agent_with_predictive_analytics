from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.db.database import get_db
from app.db.models import MetricEntry
from app.schemas.metrics import MetricInput, MetricRecord, ForecastResponse, DashboardMetrics
from app.services.forecasting import forecast_metric, METRIC_COLUMNS
from app.services.anomaly import check_and_alert

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.post("/", response_model=MetricRecord)
async def ingest_metric(data: MetricInput, db: AsyncSession = Depends(get_db)):
    record = MetricEntry(**data.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)

    await check_and_alert(record, db)

    return record


@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(MetricEntry).order_by(desc(MetricEntry.timestamp)).limit(1))
    latest = result.scalar_one_or_none()

    agg = await db.execute(
        select(
            func.avg(MetricEntry.response_time_ms),
            func.avg(MetricEntry.user_satisfaction),
            func.avg(MetricEntry.resolution_rate),
            func.avg(MetricEntry.escalation_rate),
            func.count(MetricEntry.id),
        )
    )
    row = agg.one()

    return DashboardMetrics(
        latest=latest,
        avg_response_time=round(row[0] or 0, 2),
        avg_satisfaction=round(row[1] or 0, 2),
        avg_resolution_rate=round(row[2] or 0, 4),
        avg_escalation_rate=round(row[3] or 0, 4),
        total_records=row[4] or 0,
    )


@router.get("/history", response_model=list[MetricRecord])
async def get_history(limit: int = Query(100, ge=1, le=500), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(MetricEntry).order_by(desc(MetricEntry.timestamp)).limit(limit)
    )
    return result.scalars().all()


@router.get("/forecast/{metric}", response_model=ForecastResponse)
async def get_forecast(
    metric: str,
    periods: int = Query(7, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
):
    if metric not in METRIC_COLUMNS:
        raise HTTPException(status_code=400, detail=f"Unknown metric. Choose from: {METRIC_COLUMNS}")
    try:
        return await forecast_metric(metric, db, periods)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/seed", response_model=dict)
async def seed_sample_data(count: int = Query(60, ge=10, le=200), db: AsyncSession = Depends(get_db)):
    import numpy as np
    from datetime import timedelta, datetime, timezone

    np.random.seed(0)
    base_time = datetime.now(timezone.utc) - timedelta(days=count)

    for i in range(count):
        record = MetricEntry(
            timestamp=base_time + timedelta(days=i),
            response_time_ms=float(np.random.normal(1200, 300)),
            user_satisfaction=float(np.clip(np.random.normal(3.8, 0.6), 1, 5)),
            resolution_rate=float(np.clip(np.random.normal(0.75, 0.1), 0, 1)),
            escalation_rate=float(np.clip(np.random.normal(0.15, 0.07), 0, 1)),
            active_sessions=int(np.random.normal(50, 15)),
            messages_per_session=float(np.random.normal(6, 1.5)),
        )
        db.add(record)

    await db.commit()
    return {"seeded": count}