from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import Conversation
from app.schemas.chat import ChatRequest, ChatResponse, ConversationMessage
from app.services import advisor
from app.services.metrics_deriver import derive_and_save
from app.services.anomaly import check_and_alert

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    turn = await advisor.get_current_turn(request.session_id, db)
    context = await advisor.get_conversation_context(request.session_id, db)

    reply, steps, response_time_ms = await advisor.tree_of_thought(request.message, context)

    await advisor.save_message(request.session_id, "user", request.message, turn, db)
    await advisor.save_message(request.session_id, "assistant", reply, turn, db)

    metric_record = await derive_and_save(request.session_id, turn, steps, response_time_ms, db)
    await check_and_alert(metric_record, db)

    summary = await advisor.maybe_summarize(request.session_id, turn, db)

    return ChatResponse(
        session_id=request.session_id,
        reply=reply,
        reasoning_steps=steps,
        turn_number=turn,
        summary_generated=summary is not None,
        summary=summary,
    )


@router.get("/{session_id}/history", response_model=list[ConversationMessage])
async def get_history(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.session_id == session_id)
        .order_by(Conversation.turn_number)
    )
    return result.scalars().all()