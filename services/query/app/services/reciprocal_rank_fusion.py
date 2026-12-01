
def reciprocal_rank_fusion(
    result_lists: list[list],
    k: int = 60
):

    # Store combined RRF scores
    scores = {}

    # Store actual chunk information
    chunks = {}

    # Loop through each search result list
    for result in result_lists:

        # Loop through each chunk
        for rank, chunk in enumerate(result, start=1):

            chunk_id = chunk["id"]

            # Calculate RRF score
            score = 1 / (k + rank)

            # Initialize score if chunk is new
            if chunk_id not in scores:
                scores[chunk_id] = 0

            # Add score
            scores[chunk_id] += score

            # Store chunk information
            chunks[chunk_id] = chunk

    # Sort chunk IDs by RRF score
    sorted_ids = sorted(
        scores,
        key=lambda chunk_id: scores[chunk_id],
        reverse=True
    )

    # Create final results
    fused_results = []

    for chunk_id in sorted_ids:

        # Get original chunk
        chunk = dict(chunks[chunk_id])

        # Add RRF score
        chunk["rrf_score"] = scores[chunk_id]

        # Add chunk to results
        fused_results.append(chunk)

    return fused_results
