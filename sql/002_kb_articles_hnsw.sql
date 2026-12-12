-- Approximate nearest-neighbour index for cosine distance (<=>).
-- vector_cosine_ops must match the operator used in queries.
CREATE INDEX IF NOT EXISTS kb_articles_embedding_hnsw
    ON kb_articles USING hnsw (embedding vector_cosine_ops);
