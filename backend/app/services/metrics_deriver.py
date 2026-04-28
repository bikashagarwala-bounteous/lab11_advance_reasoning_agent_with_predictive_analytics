import random
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, distinct
from datetime import datetime, timezone, timedelta

from app.db.models import MetricEntry, Conversation
from app.schemas.chat import ThoughtStep


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


async def _count_active_sessions(db: AsyncSession) -> int:
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    result = await db.execute(
        select(func.count(distinct(Conversation.session_id))).where(
            Conversation.timestamp >= one_hour_ago
        )
    )
    return result.scalar_one() or 1


async def derive_and_save(
    session_id: str,
    turn: int,
    steps: list[ThoughtStep],
    response_time_ms: float,
    db: AsyncSession,
) -> MetricEntry:
    scores = [s.score for s in steps]
    best_score = max(scores)
    worst_score = min(scores)
    avg_score = sum(scores) / len(scores)

    # Best branch score (0-1) → satisfaction (1-5), small jitter so it's not mechanical
    satisfaction = _clamp(1.0 + best_score * 4.0 + random.uniform(-0.2, 0.2), 1.0, 5.0)

    # High avg score means the bot handled it well → high resolution
    resolution_rate = _clamp(avg_score + random.uniform(-0.05, 0.05), 0.0, 1.0)

    # Bad worst-branch score means the bot struggled on at least one path → escalation risk
    escalation_rate = _clamp((1.0 - worst_score) * 0.5 + random.uniform(-0.03, 0.03), 0.0, 1.0)

    active_sessions = await _count_active_sessions(db)

    record = MetricEntry(
        response_time_ms=round(response_time_ms, 2),
        user_satisfaction=round(satisfaction, 3),
        resolution_rate=round(resolution_rate, 4),
        escalation_rate=round(escalation_rate, 4),
        active_sessions=active_sessions,
        messages_per_session=float(turn),
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record