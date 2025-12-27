-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create the reference_indicators table
CREATE TABLE IF NOT EXISTS reference_indicators (
    id BIGSERIAL PRIMARY KEY,
    reference_id INTEGER NOT NULL,
    label TEXT NOT NULL,
    metric TEXT NOT NULL,
    type TEXT NOT NULL,
    unit TEXT,
    definition TEXT NOT NULL,
    combined_text TEXT NOT NULL,
    embedding vector(1536),  -- 1536 dimensions for Gemini embedding-001
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index on reference_id for faster lookups
CREATE INDEX IF NOT EXISTS idx_reference_id ON reference_indicators(reference_id);

-- Create index on unit for filtering
CREATE INDEX IF NOT EXISTS idx_unit ON reference_indicators(unit);

-- Create index on type for filtering (kept for compatibility)
CREATE INDEX IF NOT EXISTS idx_type ON reference_indicators(type);

-- Create vector similarity index using HNSW (Hierarchical Navigable Small World)
CREATE INDEX IF NOT EXISTS idx_embedding ON reference_indicators
USING hnsw (embedding vector_cosine_ops);

-- Create RPC function for vector similarity search
CREATE OR REPLACE FUNCTION match_indicators(
    query_embedding vector(1536),
    unit_filter TEXT DEFAULT NULL,
    type_filter TEXT DEFAULT NULL,
    match_threshold FLOAT DEFAULT 0.0,
    match_count INT DEFAULT 10
)
RETURNS TABLE (
    reference_id INTEGER,
    label TEXT,
    metric TEXT,
    type TEXT,
    unit TEXT,
    definition TEXT,
    combined_text TEXT,
    similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        ri.reference_id,
        ri.label,
        ri.metric,
        ri.type,
        ri.unit,
        ri.definition,
        ri.combined_text,
        1 - (ri.embedding <=> query_embedding) AS similarity
    FROM reference_indicators ri
    WHERE
        (unit_filter IS NULL OR ri.unit = unit_filter)
        AND (type_filter IS NULL OR ri.type = type_filter)
        AND (1 - (ri.embedding <=> query_embedding)) >= match_threshold
    ORDER BY ri.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- Create a trigger to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Drop existing trigger if it exists, then create it
DROP TRIGGER IF EXISTS update_reference_indicators_updated_at ON reference_indicators;

CREATE TRIGGER update_reference_indicators_updated_at
    BEFORE UPDATE ON reference_indicators
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Add comment to table
COMMENT ON TABLE reference_indicators IS 'Stores reference indicators with vector embeddings for semantic similarity search';
COMMENT ON COLUMN reference_indicators.embedding IS 'Vector embedding (1536 dimensions) generated using Gemini embedding-001 model';
COMMENT ON FUNCTION match_indicators IS 'Performs vector similarity search on indicators with optional type and/or unit filtering';
