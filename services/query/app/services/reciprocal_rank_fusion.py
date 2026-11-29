

def reciprocal_rank_fusion(
        result_lists:list[list],
        k:int = 60
):

    # store the combined rrf scores
    scores = {}

    #store the actual chunk information
    chunks = {}

    # Loop through each search result list
    for result in result_lists:

        # Loop through each chunk inside the current list
        for rank, chunk in enumerate(result,start=1):

            chunk_id = chunk["id"]

            #calculate rrf score
            score = 1/(k+rank)

            # Initialize score if this chunk is new
            if chunk_id not in scores:
                scores[chunk_id] = 0

            # Add the score to the existing score
            scores[chunk_id] += score

            # Store the chunk information
            chunks[chunk_id] = chunk

        sorted_ids = sorted(
            scores,
            key=lambda chunk_id: scores[chunk_id],
            reverse=True
        )

        # Create the final result list
        fused_results = []

        # Convert database record into dictionary
        chunk = dict(chunks[chunk_id])

         # Add RRF score to the chunk
        chunk["rrf_score"] = scores[chunk_id]

        # Add chunk to final results
        fused_results.append(chunk)

    return fused_results









