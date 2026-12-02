
from typing import Literal
from uuid import UUID
from math import isfinite

from pgvector import Vector

from shared.database import get_pool


MemoryType = Literal[
    "personal_fact",
    "professional_fact",
    "goal",
    "preference",
    "learning_preference",
    "work_context",
]


def validate_embedding(embedding: list[float]) -> None:
    if len(embedding) != 1536:
        raise ValueError("Embedding must have 1536 dimensions")

    if not all(isfinite(value) for value in embedding):
        raise ValueError("Invalid embedding values")


def validate_memory(content: str, importance: float) -> None:
    if not content or not content.strip():
        raise ValueError("Memory content cannot be empty")

    if not isfinite(importance) or not 0 <= importance <= 1:
        raise ValueError("Importance must be between 0 and 1")


# Save memory
async def save_memory(
    user_id: UUID,
    content: str,
    memory_type: MemoryType,
    embedding: list[float],
    source_message_id: UUID | None = None,
    importance: float = 0.5,
) -> dict:

    validate_memory(content, importance)
    validate_embedding(embedding)

    query = """
        INSERT INTO memories (
            user_id, content, memory_type,
            embedding, source_message_id, importance
        )
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING
            id, user_id, content, memory_type,
            source_message_id, importance,
            created_at, updated_at
    """

    pool = get_pool()

    async with pool.acquire() as connection:
        if source_message_id is not None:
            valid_source = await connection.fetchval(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM messages m
                    JOIN conversations c
                        ON c.id = m.conversation_id
                    WHERE m.id = $1
                      AND c.user_id = $2
                )
                """,
                source_message_id,
                user_id,
            )

            if not valid_source:
                raise ValueError("Invalid source message")

        memory = await connection.fetchrow(
            query,
            user_id,
            content.strip(),
            memory_type,
            Vector(embedding),
            source_message_id,
            importance,
        )

        return dict(memory)


# Retrieve relevant memories
async def retrieve_memories(
    user_id: UUID,
    query_embedding: list[float],
    limit: int = 5,
    memory_types: list[MemoryType] | None = None,
) -> list[dict]:

    validate_embedding(query_embedding)

    if not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20")

    if memory_types is not None and not memory_types:
        raise ValueError("memory_types cannot be empty")

    query = """
        SELECT
            id,
            content,
            memory_type,
            importance,
            1 - (embedding <=> $1::vector) AS similarity
        FROM memories
        WHERE user_id = $2
          AND ($3::varchar[] IS NULL OR memory_type = ANY($3))
        ORDER BY embedding <=> $1::vector
        LIMIT $4
    """

    pool = get_pool()

    async with pool.acquire() as connection:
        memories = await connection.fetch(
            query,
            Vector(query_embedding),
            user_id,
            memory_types,
            limit,
        )

        return [dict(memory) for memory in memories]


# Find similar memories
async def find_similar_memories(
    user_id: UUID,
    embedding: list[float],
    threshold: float = 0.90,
) -> list[dict]:

    validate_embedding(embedding)

    if not isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Invalid similarity threshold")

    query = """
        SELECT
            id,
            content,
            memory_type,
            importance,
            1 - (embedding <=> $1::vector) AS similarity
        FROM memories
        WHERE user_id = $2
          AND 1 - (embedding <=> $1::vector) >= $3
        ORDER BY embedding <=> $1::vector
        LIMIT 5
    """

    pool = get_pool()

    async with pool.acquire() as connection:
        memories = await connection.fetch(
            query,
            Vector(embedding),
            user_id,
            threshold,
        )

        return [dict(memory) for memory in memories]


# Update memory
async def update_memory(
    memory_id: UUID,
    user_id: UUID,
    content: str,
    memory_type: MemoryType,
    embedding: list[float],
    importance: float = 0.5,
) -> dict | None:

    validate_memory(content, importance)
    validate_embedding(embedding)

    query = """
        UPDATE memories
        SET
            content = $3,
            memory_type = $4,
            embedding = $5,
            importance = $6,
            updated_at = NOW()
        WHERE id = $1 AND user_id = $2
        RETURNING
            id, user_id, content, memory_type,
            source_message_id, importance,
            created_at, updated_at
    """

    pool = get_pool()

    async with pool.acquire() as connection:
        memory = await connection.fetchrow(
            query,
            memory_id,
            user_id,
            content.strip(),
            memory_type,
            Vector(embedding),
            importance,
        )

        return dict(memory) if memory else None


# Delete memory
async def delete_memory(
    memory_id: UUID,
    user_id: UUID,
) -> bool:

    query = """
        DELETE FROM memories
        WHERE id = $1 AND user_id = $2
    """

    pool = get_pool()

    async with pool.acquire() as connection:
        result = await connection.execute(
            query,
            memory_id,
            user_id,
        )

        return result == "DELETE 1"


# Get user's memories
async def get_user_memories(
    user_id: UUID,
    limit: int = 50,
) -> list[dict]:

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    query = """
        SELECT
            id, content, memory_type,
            importance, source_message_id,
            created_at, updated_at
        FROM memories
        WHERE user_id = $1
        ORDER BY importance DESC, updated_at DESC
        LIMIT $2
    """

    pool = get_pool()

    async with pool.acquire() as connection:
        memories = await connection.fetch(
            query,
            user_id,
            limit,
        )

        return [dict(memory) for memory in memories]
