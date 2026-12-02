CREATE TABLE memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL,

    content TEXT NOT NULL,

    memory_type VARCHAR(50) NOT NULL
        CHECK (
            memory_type IN (
                'personal_fact',
                'professional_fact',
                'goal',
                'preference',
                'learning_preference',
                'work_context'
            )
        ),

    embedding VECTOR(1536) NOT NULL,

    importance REAL NOT NULL DEFAULT 0.5
        CHECK (importance >= 0 AND importance <= 1),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Find memories belonging to a particular user
CREATE INDEX idx_memories_user_type
ON memories(user_id, memory_type);

-- Semantic similarity search
CREATE INDEX idx_memories_embedding
ON memories
USING hnsw (embedding vector_cosine_ops);