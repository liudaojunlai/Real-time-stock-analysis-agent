from __future__ import annotations
from fastapi import APIRouter
from pydantic import BaseModel
from backend.agent.orchestrator import agent_orchestrator

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    history: list[dict] | None = None


class ChatResponse(BaseModel):
    response: str
    chart_data: dict
    tool_calls: list[dict]
    rounds: int


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    result = await agent_orchestrator.run(request.message, request.history)
    return result
