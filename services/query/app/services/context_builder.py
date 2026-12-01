

def build_context(
        documents:list[dict]
) -> str:

    context_parts = []

    # Loop through retrieved documents
    for index, doc in enumerate(documents,start=1):

        # Extract document text
        text = doc.get("text","").strip()

        # Skip empty documents
        if not text:
            continue

        # Get chunk ID
        chunk_id = doc.get("id","unknown")

        # Format each chunk
        context_part = (
            f"[Source {index} | Chunk ID: {chunk_id}]\n"
            f"{text}"
        )

        context_parts.append(context_part)

        # Combine all chunks into one context
        context = "\n\n---\n\n".join(context_parts)

        return context


