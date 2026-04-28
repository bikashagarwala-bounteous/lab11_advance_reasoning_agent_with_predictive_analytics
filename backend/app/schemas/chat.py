from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ThoughtStep(BaseModel):
    branch: int
    thought: str
    score: float


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    reasoning_steps: list[ThoughtStep]
    turn_number: int
    summary_generated: bool
    summary: Optional[str] = None


class ConversationMessage(BaseModel):
    role: str
    content: str
    turn_number: int

    class Config:
        from_attributes = True