import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.services.context_builder import build_context
from app.services.retrieval_service import retrieve_chunks
from app.services.llm_service import generate_answer
from app.services.embedding_service import generate_query_embedding
from app.services.cache_service import ensure_index, lookup, store
from shared.config import settings


logger = logging.getLogger(__name__)


async def chat(question: str):

    try:
        embedding = await generate_query_embedding(question)
        async with Redis.from_url(
            settings.redis_url, socket_connect_timeout=1, socket_timeout=2
        ) as redis:
            cache_version = None
            try:
                await ensure_index(redis)
                cached_answer, cache_version = await lookup(redis, embedding)
            except RedisError:
                logger.warning("Semantic cache unavailable", exc_info=True)
            else:
                if cached_answer is not None:
                    yield cached_answer
                    return

            documents = await retrieve_chunks(question, query_embedding=embedding)
            context = build_context(documents)
            answer_parts = []
            async for chunk in generate_answer(question, context):
                answer_parts.append(chunk)
                yield chunk

            if cache_version is not None:
                try:
                    await store(redis, question, "".join(answer_parts), embedding, cache_version)
                except RedisError:
                    logger.warning("Could not store semantic answer", exc_info=True)

    except Exception:
        logger.exception("Chat request failed")
        yield "\n\nSorry, something went wrong while generating the answer."
