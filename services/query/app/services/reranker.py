
from sentence_transformers import CrossEncoder

# Load reranking model
model = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

def rerank_documents(query,documents,top_k=5):

    if not documents:
        return []

    # create query and document pair
    pairs = [
        [query, document["content"]]
        for document in documents
    ]

    # calculate relevance score 
    scores = model.predict(pairs)

    # Attach scores to documents
    results = [
        {
            **doc,
            "rerank_score":float(score)

        }
        for doc,score in zip(documents,scores)
    ]

    # Sort by highest relevance score
    results.sort(
        key=lambda x:x["rerank_score"],
        reverse=True
    )

    return results[:top_k]
