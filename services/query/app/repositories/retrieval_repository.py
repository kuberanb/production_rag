
import asyncpg
from shared.database import get_pool

async def vector_search(embedding:list[float],top_k:int = 30 )->list[asyncpg.Record]:

    pool = await get_pool()

    query = """
        SELECT
            dc.id,
            dc.document_id,
            dc.chunk_index,
            dc.content,
            dc.metadata,
            d.filename,
            dc.embedding <=> $1 AS distance

        FROM document_chunks dc

        JOIN documents d
            ON d.id = dc.document_id

        WHERE d.status = 'completed'

        ORDER BY dc.embedding <=> $1

        LIMIT $2;
    """

    async with pool.acquire() as connection:

        results = await connection.fetch(
            query,
            embedding,
            top_k
        )
        return results


async def keyword_search(
        question:str,
        top_k:int = 30,
)-> list[asyncpg.Record]:

    pool = await get_pool()

    query = """
        SELECT
            dc.id,
            dc.document_id,
            dc.chunk_index,
            dc.content,
            dc.metadata,
            d.filename,

            ts_rank_cd(
                dc.search_vector,
                websearch_to_tsquery('english', $1)
            ) AS rank

        FROM document_chunks dc

        JOIN documents d
            ON d.id = dc.document_id

        WHERE
            d.status = 'completed'
            AND dc.search_vector @@
                websearch_to_tsquery('english', $1)

        ORDER BY rank DESC

        LIMIT $2;
    """

    async with pool.acquire() as connection:

        results = await connection.fetch(query,question,top_k)

        return results

