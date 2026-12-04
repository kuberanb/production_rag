"""Semantic answer cache shared by query and document ingestion."""

import hashlib
import struct
from uuid import uuid4

from redis.asyncio import Redis
from redis.commands.search.query import Query
from redis.exceptions import ResponseError

from shared.config import settings


INDEX = "rag_semantic_v1"
KEY_PREFIX = "rag:answer:"
VERSION_KEY = "rag:kb_version"
TTL_SECONDS = 24 * 60 * 60
MAX_DISTANCE = 0.08


def _vector_bytes(embedding: list[float]) -> bytes:
    if len(embedding) != settings.embedding_dimensions:
        raise ValueError("Unexpected embedding dimensions")
    return struct.pack(f"<{len(embedding)}f", *embedding)


def _scope(version: str) -> str:
    # Model or prompt changes must not reuse answers from an older deployment.
    value = f"{version}:{settings.embedding_model}:{settings.llm_model}:{settings.llm_fallback_model}:prompt-v1"
    return hashlib.sha256(value.encode()).hexdigest()


async def current_version(redis: Redis) -> str:
    value = await redis.get(VERSION_KEY)
    if value is None:
        await redis.set(VERSION_KEY, uuid4().hex, nx=True)
        value = await redis.get(VERSION_KEY)
    return value.decode() if isinstance(value, bytes) else value


async def rotate_version() -> None:
    """Make earlier cached answers unavailable after a document change."""
    async with Redis.from_url(settings.redis_url, socket_connect_timeout=1) as redis:
        await redis.set(VERSION_KEY, uuid4().hex)


async def ensure_index(redis: Redis) -> None:
    try:
        await redis.ft(INDEX).info()
        return
    except ResponseError as exc:
        if "unknown index name" not in str(exc).lower():
            raise

    try:
        await redis.execute_command(
            "FT.CREATE", INDEX, "ON", "HASH", "PREFIX", 1, KEY_PREFIX,
            "SCHEMA", "scope", "TAG", "question", "TEXT", "NOINDEX",
            "answer", "TEXT", "NOINDEX", "embedding", "VECTOR", "HNSW", 6,
            "TYPE", "FLOAT32", "DIM", settings.embedding_dimensions,
            "DISTANCE_METRIC", "COSINE",
        )
    except ResponseError as exc:
        # Another query instance may have created the index concurrently.
        if "index already exists" not in str(exc).lower():
            raise


async def lookup(redis: Redis, embedding: list[float]) -> tuple[str | None, str]:
    version = await current_version(redis)
    query = (
        Query(f"(@scope:{{{_scope(version)}}})=>[KNN 1 @embedding $vec AS distance]")
        .sort_by("distance")
        .return_fields("answer", "distance")
        .paging(0, 1)
        .dialect(2)
    )
    result = await redis.ft(INDEX).search(
        query, query_params={"vec": _vector_bytes(embedding)}
    )

    if result.docs and float(result.docs[0].distance) <= MAX_DISTANCE:
        if await current_version(redis) == version:
            answer = result.docs[0].answer
            return (answer.decode() if isinstance(answer, bytes) else answer), version
    return None, version


async def store(
    redis: Redis, question: str, answer: str,
    embedding: list[float], version: str,
) -> None:
    if not answer or await current_version(redis) != version:
        return

    key = f"{KEY_PREFIX}{uuid4().hex}"
    async with redis.pipeline(transaction=True) as pipe:
        pipe.hset(key, mapping={
            "scope": _scope(version),
            "question": question,
            "answer": answer,
            "embedding": _vector_bytes(embedding),
        })
        pipe.expire(key, TTL_SECONDS)
        await pipe.execute()
