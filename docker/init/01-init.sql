-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Copy the schema from our main database directory
\i /docker-entrypoint-initdb.d/supabase_schema.sql

-- Create additional indexes for better performance
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_timestamp ON workflow_steps(timestamp);
CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_embedding_vector ON knowledge_base USING ivfflat (embedding_vector) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_created_at ON knowledge_base(created_at);

-- Create functions for similarity search
CREATE OR REPLACE FUNCTION match_documents(
  query_embedding vector(1536),
  match_threshold float,
  match_count int
)
RETURNS TABLE (
  id uuid,
  content text,
  metadata jsonb,
  similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    kb.id,
    kb.content,
    kb.metadata,
    1 - (kb.embedding_vector <=> query_embedding) AS similarity
  FROM knowledge_base kb
  WHERE 1 - (kb.embedding_vector <=> query_embedding) > match_threshold
  ORDER BY kb.embedding_vector <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Insert some initial data for testing
INSERT INTO projects (name, description, type, status, github_repo) VALUES
('AI Workspace Setup', 'Multi-profile VS Code workspace with AI assistance', 'workspace', 'active', NULL),
('Docker Supabase', 'Local Supabase deployment with Docker', 'infrastructure', 'active', NULL)
ON CONFLICT (name) DO NOTHING;