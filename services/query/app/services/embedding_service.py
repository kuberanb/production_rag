
from openai import AsyncOpenAI
from shared.config import settings


client = AsyncOpenAI(
    api_key=settings.openai_api_key
)

async def generate_query_embedding(question:str,)-> list[float]:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    response = await client.embeddings.create(
        model=settings.embedding_model,
        input=question.strip(),
        dimensions=settings.embedding_dimensions
    )

    embedding = response.data[0].embedding

    if len(embedding) != settings.embedding_dimensions:
        raise ValueError(
            f"Expected {settings.embedding_dimensions} dimensions, "
            f"received {len(embedding)}"
        )
    
    return embedding
