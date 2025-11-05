-- Simple RAG Database Setup for AI Workspace
-- Works with standard PostgreSQL + pgvector

-- Check extensions
SELECT 'Checking extensions...' as status;

-- Verify extensions are available
SELECT name, installed_version 
FROM pg_extension 
WHERE name IN ('uuid-ossp', 'pgcrypto', 'vector');

-- Create simple RAG tables
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    type VARCHAR(100) DEFAULT 'general',
    status VARCHAR(50) DEFAULT 'active',
    github_repo VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Workflow tracking
CREATE TABLE IF NOT EXISTS workflow_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    step_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    code_changes TEXT[],
    outcome TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Documentation
CREATE TABLE IF NOT EXISTS documentation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    doc_type VARCHAR(50) DEFAULT 'general',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Knowledge base with vectors for RAG
CREATE TABLE IF NOT EXISTS knowledge_base (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255),
    content TEXT NOT NULL,
    content_type VARCHAR(50) DEFAULT 'general',
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    embedding_vector vector(1536),
    ai_provider VARCHAR(50) DEFAULT 'gemini',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);
CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_project_id ON knowledge_base(project_id);

-- Vector similarity index (using cosine distance)
CREATE INDEX IF NOT EXISTS idx_knowledge_base_embedding 
ON knowledge_base USING hnsw (embedding_vector vector_cosine_ops);

-- Function for vector similarity search
CREATE OR REPLACE FUNCTION match_documents(
  query_embedding vector(1536),
  match_threshold float DEFAULT 0.7,
  match_count int DEFAULT 5
)
RETURNS TABLE (
  id uuid,
  title text,
  content text,
  similarity float,
  metadata jsonb
)
LANGUAGE sql
AS $$
  SELECT
    kb.id,
    kb.title,
    kb.content,
    1 - (kb.embedding_vector <=> query_embedding) AS similarity,
    kb.metadata
  FROM knowledge_base kb
  WHERE kb.embedding_vector IS NOT NULL
    AND 1 - (kb.embedding_vector <=> query_embedding) > match_threshold
  ORDER BY kb.embedding_vector <=> query_embedding
  LIMIT match_count;
$$;

-- Insert initial projects
INSERT INTO projects (name, description, type, status) VALUES
('AI Workspace Setup', 'Multi-profile VS Code workspace with AI assistance', 'workspace', 'active'),
('Supabase RAG Setup', 'Vector database configuration for RAG functionality', 'infrastructure', 'active')
ON CONFLICT (name) DO NOTHING;

-- Insert sample knowledge
INSERT INTO knowledge_base (title, content, content_type, ai_provider, metadata) 
VALUES 
('RAG System Overview', 'This system uses vector embeddings to store and retrieve relevant context for AI conversations. It supports both Google Gemini and Claude AI providers.', 'documentation', 'gemini', '{"source": "setup"}'),
('Vector Search Guide', 'Use the match_documents function to find similar content. Pass a query embedding and get back ranked results based on cosine similarity.', 'documentation', 'gemini', '{"source": "setup"}')
ON CONFLICT DO NOTHING;

-- Verify setup
SELECT 
  'RAG Database Setup Complete!' as status,
  (SELECT COUNT(*) FROM projects) as project_count,
  (SELECT COUNT(*) FROM knowledge_base) as knowledge_count,
  CASE 
    WHEN EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') 
    THEN 'Vector extension ready'
    ELSE 'No vector support'
  END as vector_status;