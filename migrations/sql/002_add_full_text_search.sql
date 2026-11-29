
-- Add a generated full-text search column.
ALTER TABLE document_chunks
ADD COLUMN search_vector TSVECTOR
GENERATED ALWAYS AS (
    to_tsvector('english', COALESCE(content, ''))
) STORED;


-- Create a GIN index for efficient keyword searching.
CREATE INDEX IF NOT EXISTS idx_document_chunks_search_vector
ON document_chunks
USING GIN (search_vector);
