CREATE UNIQUE INDEX IF NOT EXISTS uq_messages_id_conversation
ON messages(id, conversation_id);

CREATE TABLE memory_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    memory_id UUID NOT NULL
        REFERENCES memories(id)
        ON DELETE CASCADE,

    message_id UUID NOT NULL,

    conversation_id UUID NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Ensure message belongs to the specified conversation
    CONSTRAINT fk_memory_sources_message
        FOREIGN KEY (message_id, conversation_id)
        REFERENCES messages(id, conversation_id)
        ON DELETE CASCADE,

    -- Prevent duplicate source associations
    CONSTRAINT uq_memory_sources
        UNIQUE (memory_id, message_id)
);

-- Find all source messages for a memory
CREATE INDEX idx_memory_sources_memory
ON memory_sources(memory_id);

-- Find all memories associated with a message
CREATE INDEX idx_memory_sources_message
ON memory_sources(message_id);

-- Find memory sources belonging to a conversation
CREATE INDEX idx_memory_sources_conversation
ON memory_sources(conversation_id);
