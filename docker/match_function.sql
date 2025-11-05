CREATE OR REPLACE FUNCTION match_documents(
  query_embedding vector(1536),
  match_threshold float DEFAULT 0.7,
  match_count int DEFAULT 5
)
RETURNS TABLE (
  id uuid,
  title text,
  content text,
  content_type text,
  similarity float,
  metadata jsonb,
  created_at timestamp with time zone
)
LANGUAGE sql
AS $$
  SELECT
    kb.id,
    kb.title,
    kb.content,
    kb.content_type,
    1 - (kb.embedding_vector <=> query_embedding) AS similarity,
    kb.metadata,
    kb.created_at
  FROM knowledge_base kb
  WHERE kb.embedding_vector IS NOT NULL
    AND 1 - (kb.embedding_vector <=> query_embedding) > match_threshold
  ORDER BY kb.embedding_vector <=> query_embedding
  LIMIT match_count;
$$;