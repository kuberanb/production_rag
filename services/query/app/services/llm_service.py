
import logging

from openai import AsyncOpenAI, RateLimitError
from shared.config import settings

logger = logging.getLogger(__name__)

client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    max_retries=3,
)

async def generate_answer(
        question:str,
        context:str
):
    messages = [
        {
            "role":"system",
            "content":"""
You are a helpful AI assistant.

Answer the user's question using only the provided context.

If the answer is not available in the context,
clearly say that you don't have enough information.

Do not make up information.
"""
        },
        {
            "role":"user",
            "content":f"""
Context:{context}

Question:{question}
"""
        }
    ]
    try:
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=messages,
            temperature=0.2,
            stream=True,
        )
    except RateLimitError:
        logger.warning("Primary LLM rate-limited; using fallback model")
        response = await client.chat.completions.create(
            model=settings.llm_fallback_model,
            messages=messages,
            reasoning_effort="none",
            stream=True,
        )

    # Receive and yield each generated token
    async for chunk in response:

        content = chunk.choices[0].delta.content

        if content:
            yield content

