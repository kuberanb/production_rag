
import logging
from uuid import UUID

from openai import AsyncOpenAI
from pgvector import Vector

from shared.config import settings
from shared.database import get_pool

from app.schemas.memory import MemoryExtractionResult
from app.services.memory_service import find_similar_memories


logger = logging.getLogger(__name__)

client = AsyncOpenAI(
    api_key=settings.openai_api_key
)


async def generate_embeddings(
    contents: list[str],
) -> list[list[float]]:

    if not contents:
        return []

    response = await client.embeddings.create(
        model=settings.embedding_model,
        input=contents,
    )

    # Keep embeddings in the same order as the input contents.
    embedding_data = sorted(
        response.data,
        key=lambda item: item.index,
    )

    embeddings = [
        item.embedding
        for item in embedding_data
    ]

    if len(embeddings) != len(contents):
        raise ValueError(
            "Embedding count does not match input count"
        )

    for embedding in embeddings:
        if len(embedding) != settings.embedding_dimensions:
            raise ValueError(
                "Invalid embedding dimensions"
            )

    return embeddings


async def save_memory_with_sources(
    user_id: UUID,
    content: str,
    memory_type: str,
    embedding: list[float],
    importance: float,
    source_message_ids: list[UUID],
    existing_memory_id: UUID | None = None,
) -> str | None:

    # Remove duplicate source IDs while preserving order.
    source_message_ids = list(
        dict.fromkeys(source_message_ids)
    )

    if not source_message_ids:
        logger.warning(
            "Skipping memory because it has no source messages"
        )
        return None

    pool = await get_pool()

    async with pool.acquire() as connection:

        async with connection.transaction():

            # Verify that every source message belongs to this user.
            query = """
                SELECT m.id
                FROM messages AS m
                JOIN conversations AS c
                    ON c.id = m.conversation_id
                WHERE m.id = ANY($1::uuid[])
                  AND c.user_id = $2
            """

            valid_sources = await connection.fetch(
                query,
                source_message_ids,
                user_id,
            )

            if len(valid_sources) != len(source_message_ids):
                logger.warning(
                    "Skipping memory because some source messages "
                    "do not belong to user %s",
                    user_id,
                )
                return None

            memory_id = None
            action = "created"

            # Try updating an existing similar memory.
            if existing_memory_id is not None:

                query = """
                    UPDATE memories
                    SET
                        content = $3,
                        memory_type = $4,
                        embedding = $5,
                        importance = $6,
                        updated_at = NOW()
                    WHERE id = $1
                      AND user_id = $2
                    RETURNING id
                """

                row = await connection.fetchrow(
                    query,
                    existing_memory_id,
                    user_id,
                    content,
                    memory_type,
                    Vector(embedding),
                    importance,
                )

                if row:
                    memory_id = row["id"]
                    action = "updated"

            # Insert a new memory if no existing memory was updated.
            if memory_id is None:

                query = """
                    INSERT INTO memories (
                        user_id,
                        content,
                        memory_type,
                        embedding,
                        importance
                    )
                    VALUES ($1, $2, $3, $4, $5)
                    RETURNING id
                """

                row = await connection.fetchrow(
                    query,
                    user_id,
                    content,
                    memory_type,
                    Vector(embedding),
                    importance,
                )

                memory_id = row["id"]

            # Save all source message relationships.
            query = """
                INSERT INTO memory_sources (
                    memory_id,
                    message_id,
                    conversation_id
                )
                SELECT
                    $1,
                    m.id,
                    m.conversation_id
                FROM messages AS m
                JOIN conversations AS c
                    ON c.id = m.conversation_id
                WHERE m.id = ANY($2::uuid[])
                  AND c.user_id = $3
                ON CONFLICT (memory_id, message_id)
                DO NOTHING
            """

            await connection.execute(
                query,
                memory_id,
                source_message_ids,
                user_id,
            )

            return action


async def process_extracted_memories(
    user_id: UUID,
    extraction_result: MemoryExtractionResult,
) -> dict:

    memories = extraction_result.memories

    if not memories:
        return {
            "created": 0,
            "updated": 0,
            "skipped": 0,
        }

    # Generate embeddings for all extracted memories.
    contents = [
        memory.content
        for memory in memories
    ]

    embeddings = await generate_embeddings(contents)

    created = 0
    updated = 0
    skipped = 0

    # Process each extracted memory.
    for memory, embedding in zip(memories, embeddings):

        # Find semantically similar existing memories.
        similar_memories = await find_similar_memories(
            user_id=user_id,
            embedding=embedding,
            threshold=0.90,
        )

        existing_memory_id = None

        if similar_memories:
            existing_memory_id = similar_memories[0]["id"]

        # Save or update the memory and its source relationships.
        action = await save_memory_with_sources(
            user_id=user_id,
            content=memory.content,
            memory_type=memory.memory_type,
            embedding=embedding,
            importance=memory.importance,
            source_message_ids=memory.source_message_ids,
            existing_memory_id=existing_memory_id,
        )

        if action == "created":
            created += 1

        elif action == "updated":
            updated += 1

        else:
            skipped += 1

    return {
        "created": created,
        "updated": updated,
        "skipped": skipped,
    }
