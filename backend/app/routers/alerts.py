import asyncio
import json
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sse_starlette.sse import EventSourceResponse

from app.db.database import get_db
from app.db.models import Alert
from app.schemas.alerts import AlertRecord, PrescriptiveAction
from app.core.alert_bus import alert_bus
from app.services.anomaly import get_prescriptive_actions

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/stream")
async def stream_alerts(request: Request):
    async def event_generator():
        queue = alert_bus.subscribe()
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    alert = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield {"data": json.dumps(alert), "event": "alert"}
                except asyncio.TimeoutError:
                    yield {"data": "", "event": "heartbeat"}
        finally:
            alert_bus.unsubscribe(queue)

    return EventSourceResponse(event_generator())


@router.get("/", response_model=list[AlertRecord])
async def get_alerts(limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Alert).order_by(desc(Alert.timestamp)).limit(limit)
    )
    return result.scalars().all()


@router.get("/prescriptive", response_model=list[PrescriptiveAction])
async def get_prescriptive(db: AsyncSession = Depends(get_db)):
    actions = await get_prescriptive_actions(db)
    return [PrescriptiveAction(**a) for a in actions]