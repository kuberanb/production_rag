
import asyncio

from app.repositories.retrieval_repository import (vector_search,keyword_search)

from app.services.embedding_service import generate_query_embedding

from app.services.reciprocal_rank_fusion import reciprocal_rank_fusion

from app.services.reranker import rerank_documents


async def retrieve_chunks(
        question:str,
        top_k:int= 30,
        final_k: int = 5,
        query_embedding: list[float] | None = None,
)-> list[dict]:

    #step 1 Generate embedding for the question
    if query_embedding is None:
        query_embedding = await generate_query_embedding(question=question)

    # Step 2: Run vector search and keyword search concurrently
    vector_results, keyword_results = await asyncio.gather(
        vector_search(query_embedding, top_k),
        keyword_search(question, top_k),
    )

    # Step 3: Combine both search results using RRF
    fused_results = reciprocal_rank_fusion(
        [
            vector_results,
            keyword_results,
        ]
    )

    #step 4: Rerank fused results 
    reranked_results = await asyncio.to_thread(
        rerank_documents,
        question,
        fused_results,
        final_k
    )

    # Step 5: Return the top ranked chunks
    return reranked_results
