

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


MemoryType = Literal[
    "personal_fact",
    "professional_fact",
    "goal",
    "preference",
    "learning_preference",
    "work_context",
]


class ExtractedMemory(BaseModel):
    content: str = Field(
        min_length=1,
        description="A concise, meaningful long-term memory.",
    )

    memory_type: MemoryType

    importance: float = Field(
        default=0.5,
        ge=0,
        le=1,
        description="Importance of this memory between 0 and 1.",
    )

    source_message_ids: list[UUID] = Field(
        min_length=1,
        description="IDs of messages supporting this memory.",
    )


class MemoryExtractionResult(BaseModel):
    memories: list[ExtractedMemory] = Field(
        default_factory=list,
        description="Useful long-term memories extracted from the conversation.",
    )
