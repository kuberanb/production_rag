
from openai import AsyncOpenAI
from shared.config import settings

client = AsyncOpenAI(
    api_key=settings.openai_api_key
)

async def generate_answer(
        question:str,
        context:str
):
    response = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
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
                "content:":f"""
Context:{context}

Question:{question}
"""
            }
        ],
        temperature=0.2,
        stream=True
    )

    # Receive and yield each generated token
    async for chunk in response:

        content = chunk.choices[0].delta.content

        if content:
            yield content

