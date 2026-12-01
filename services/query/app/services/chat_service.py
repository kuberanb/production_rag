
from app.services.context_builder import build_context
from app.services.retrieval_service import retrieve_chunks
from app.services.llm_service import generate_answer


async def chat(question: str):

    try:
        # Step 1: Retrieve relevant chunks
        documents = await retrieve_chunks(question)

        # Step 2: Build context
        context = build_context(documents)

        # Step 3: Stream the answer
        async for chunk in generate_answer(question, context):
            yield chunk

    except Exception:
        # Log the actual exception in production
        yield "\n\nSorry, something went wrong while generating the answer."
