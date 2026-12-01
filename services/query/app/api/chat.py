
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.services.chat_service import chat

router = APIRouter()

class ChatRequest(BaseModel):
    question: str

@router.post("/chat")
async def chat_endpoint(request:ChatRequest):

    return StreamingResponse(
        chat(request.question),
        media_type="text/plain"
    )