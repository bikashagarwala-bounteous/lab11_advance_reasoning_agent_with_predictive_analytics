import asyncio
import time
import json
from typing import Optional
from google import genai
from google.genai import types
from google.genai import errors as genai_errors
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.config import settings
from app.core.logging import logger
from app.db.models import Conversation, ConversationSummary
from app.schemas.chat import ThoughtStep

client = genai.Client(api_key=settings.gemini_api_key)

RETRY_ATTEMPTS = 2
RETRY_BASE_DELAY = 15.0


async def _call_gemini(prompt: str, temperature: float = 0.7) -> str:
    loop = asyncio.get_event_loop()
    last_error = None

    for attempt in range(RETRY_ATTEMPTS):
        try:
            response = await loop.run_in_executor(
                None,
                lambda: client.models.generate_content(
                    model=settings.gemini_model,
                    contents=[prompt],
                    config=types.GenerateContentConfig(temperature=temperature),
                ),
            )
            return response.text
        except genai_errors.ClientError as e:
            error_json = getattr(e, "response_json", {}) or {}
            error_code = error_json.get("error", {}).get("code")

            if error_code == 429:
                delay = RETRY_BASE_DELAY * (2 ** attempt)
                logger.warning(
                    f"Rate limited by Gemini. Waiting {delay:.0f}s before retry {attempt + 1}/{RETRY_ATTEMPTS}"
                )
                await asyncio.sleep(delay)
                last_error = e
            else:
                raise
        except Exception as e:
            raise

    raise last_error


async def _generate_thought_branch(question: str, context: str, branch_id: int) -> str:
    prompt = f"""You are a business advisor. Think step by step about this business question.
This is reasoning branch {branch_id} — take a different angle than you normally would.

Context from previous conversation:
{context}

Question: {question}

Provide a concise reasoning chain (3-4 sentences) leading to a preliminary answer."""
    return await _call_gemini(prompt, temperature=0.7 + (branch_id * 0.05))


async def _score_all_thoughts(question: str, thoughts: list[str]) -> list[float]:
    """Score all branches in a single Gemini call instead of one per branch."""
    numbered = "\n\n".join(f"Branch {i+1}:\n{t}" for i, t in enumerate(thoughts))
    prompt = f"""Rate the quality of each reasoning branch for answering this business question.
Question: {question}

{numbered}

Respond with ONLY a JSON array of {len(thoughts)} floats between 0 and 1, one score per branch.
Example for 3 branches: [0.82, 0.65, 0.91]
Nothing else — just the JSON array."""

    result = await _call_gemini(prompt, temperature=0.1)
    try:
        cleaned = result.strip().strip("```json").strip("```").strip()
        scores = json.loads(cleaned)
        if isinstance(scores, list) and len(scores) == len(thoughts):
            return [float(s) for s in scores]
    except (json.JSONDecodeError, ValueError, TypeError):
        pass

    logger.warning("Could not parse batch scores, falling back to 0.5 for all branches")
    return [0.5] * len(thoughts)


async def _generate_final_answer(question: str, best_thought: str, context: str) -> str:
    prompt = f"""You are an intelligent business advisor. Using the best reasoning path below, give a clear,
actionable answer to the business question. Be concise and practical.

Context: {context}
Best reasoning: {best_thought}
Question: {question}

Give a clear, helpful answer with 1-2 specific recommendations."""
    return await _call_gemini(prompt, temperature=0.3)


async def tree_of_thought(
    question: str, context: str, num_branches: int = 3
) -> tuple[str, list[ThoughtStep], float]:
    t0 = time.monotonic()

    # Run branches sequentially to avoid firing 3 simultaneous requests on free tier
    thoughts = []
    for i in range(num_branches):
        thought = await _generate_thought_branch(question, context, i + 1)
        thoughts.append(thought)

    # Score all branches in one call (saves 2 RPM quota vs individual calls)
    scores = await _score_all_thoughts(question, thoughts)

    steps = [
        ThoughtStep(branch=i + 1, thought=t, score=s)
        for i, (t, s) in enumerate(zip(thoughts, scores))
    ]

    best_idx = scores.index(max(scores))
    best_thought = thoughts[best_idx]

    final_answer = await _generate_final_answer(question, best_thought, context)

    response_time_ms = (time.monotonic() - t0) * 1000
    return final_answer, steps, response_time_ms


async def get_conversation_context(session_id: str, db: AsyncSession) -> str:
    result = await db.execute(
        select(ConversationSummary)
        .where(ConversationSummary.session_id == session_id)
        .order_by(desc(ConversationSummary.up_to_turn))
        .limit(1)
    )
    summary_row = result.scalar_one_or_none()

    last_turn = summary_row.up_to_turn if summary_row else 0

    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.session_id == session_id,
            Conversation.turn_number > last_turn,
        )
        .order_by(Conversation.turn_number)
    )
    recent_msgs = result.scalars().all()

    context_parts = []
    if summary_row:
        context_parts.append(f"Summary of earlier conversation: {summary_row.summary}")

    for msg in recent_msgs:
        context_parts.append(f"{msg.role.upper()}: {msg.content}")

    return "\n".join(context_parts)


async def get_current_turn(session_id: str, db: AsyncSession) -> int:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.session_id == session_id, Conversation.role == "user")
        .order_by(desc(Conversation.turn_number))
        .limit(1)
    )
    last = result.scalar_one_or_none()
    return (last.turn_number if last else 0) + 1


async def save_message(session_id: str, role: str, content: str, turn: int, db: AsyncSession):
    db.add(Conversation(session_id=session_id, role=role, content=content, turn_number=turn))
    await db.commit()


async def maybe_summarize(session_id: str, turn: int, db: AsyncSession) -> Optional[str]:
    if turn % settings.summary_turn_interval != 0:
        return None

    result = await db.execute(
        select(Conversation)
        .where(Conversation.session_id == session_id)
        .order_by(Conversation.turn_number)
    )
    all_msgs = result.scalars().all()

    history_text = "\n".join(f"{m.role.upper()}: {m.content}" for m in all_msgs)
    prompt = f"""Summarize this business advisory conversation in 3-4 sentences, keeping key decisions and context.

{history_text}

Summary:"""

    summary = await _call_gemini(prompt, temperature=0.2)

    db.add(ConversationSummary(session_id=session_id, summary=summary, up_to_turn=turn))
    await db.commit()
    logger.info(f"Summary generated for session {session_id} at turn {turn}")
    return summary