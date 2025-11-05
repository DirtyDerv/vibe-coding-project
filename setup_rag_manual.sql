-- RAG Database Setup SQL Script
-- Execute this in Supabase Studio SQL Editor (http://localhost:3001)

-- 1. Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 2. Create projects table
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    type VARCHAR(100) DEFAULT 'general',
    status VARCHAR(50) DEFAULT 'active',
    github_repo VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 3. Create workflow steps table
CREATE TABLE IF NOT EXISTS workflow_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    step_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    code_changes TEXT[],
    outcome TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 4. Create documentation table
CREATE TABLE IF NOT EXISTS documentation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    doc_type VARCHAR(50) DEFAULT 'general',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 5. Create knowledge base table with vector support
CREATE TABLE IF NOT EXISTS knowledge_base (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255),
    content TEXT NOT NULL,
    content_type VARCHAR(50) DEFAULT 'general',
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    embedding_vector vector(1536),
    ai_provider VARCHAR(50) DEFAULT 'gemini',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 6. Create performance indexes
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_type ON projects(type);
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at);

CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_timestamp ON workflow_steps(timestamp);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_type ON workflow_steps(step_type);

CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);
CREATE INDEX IF NOT EXISTS idx_documentation_type ON documentation(doc_type);

CREATE INDEX IF NOT EXISTS idx_knowledge_base_project_id ON knowledge_base(project_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_content_type ON knowledge_base(content_type);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_created_at ON knowledge_base(created_at);

-- 7. Create vector similarity index for RAG
CREATE INDEX IF NOT EXISTS idx_knowledge_base_embedding 
ON knowledge_base USING hnsw (embedding_vector vector_cosine_ops) 
WITH (m = 16, ef_construction = 64);

-- 8. Create vector similarity search function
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

-- 9. Insert sample projects
INSERT INTO projects (name, description, type, status, metadata) VALUES
  (
    'AI Workspace Setup',
    'Multi-profile VS Code workspace with AI assistance and RAG capabilities',
    'workspace',
    'active',
    '{"source": "setup", "profiles": ["web-dev", "data-science"], "ai_providers": ["gemini", "claude"]}'::jsonb
  ),
  (
    'Supabase RAG Database',
    'Vector database setup for retrieval-augmented generation with Gemini and Claude',
    'infrastructure', 
    'active',
    '{"source": "setup", "features": ["vector_search", "embeddings", "similarity_matching"]}'::jsonb
  )
ON CONFLICT (name) DO NOTHING;

-- 10. Insert sample knowledge base entries
INSERT INTO knowledge_base (title, content, content_type, ai_provider, metadata) VALUES
  (
    'RAG System Overview',
    'This Retrieval-Augmented Generation (RAG) system stores project knowledge as vector embeddings, enabling semantic search and context-aware AI responses. It supports both Google Gemini and Anthropic Claude for embedding generation and text processing.',
    'documentation',
    'gemini',
    '{"source": "setup", "tags": ["rag", "overview", "embeddings"], "importance": "high"}'::jsonb
  ),
  (
    'AI Workspace Features',
    'The multi-profile workspace automatically detects project types and applies appropriate VS Code configurations. It includes profiles for web development, data science, DevOps, mobile development, and more. Each profile has specific extensions, settings, and GitHub templates.',
    'documentation',
    'gemini', 
    '{"source": "setup", "tags": ["workspace", "profiles", "automation"], "importance": "high"}'::jsonb
  ),
  (
    'Vector Search Usage',
    'Use the match_documents function to find semantically similar content. Example: SELECT * FROM match_documents(your_query_embedding, 0.7, 5). The function returns ranked results based on cosine similarity with configurable threshold and limit.',
    'guide',
    'gemini',
    '{"source": "setup", "tags": ["vector_search", "usage", "functions"], "importance": "medium"}'::jsonb
  ),
  (
    'Workflow Tracking',
    'The system tracks development workflows by storing each step with timestamps, outcomes, and metadata. This creates a searchable history of project evolution, enabling pattern recognition and automated suggestions.',
    'documentation',
    'gemini',
    '{"source": "setup", "tags": ["workflow", "tracking", "history"], "importance": "medium"}'::jsonb
  )
ON CONFLICT DO NOTHING;

-- 11. Create a view for easy project overview
CREATE OR REPLACE VIEW project_overview AS
SELECT 
  p.id,
  p.name,
  p.description,
  p.type,
  p.status,
  p.created_at,
  p.updated_at,
  COUNT(DISTINCT ws.id) as workflow_steps_count,
  COUNT(DISTINCT d.id) as documentation_count,
  COUNT(DISTINCT kb.id) as knowledge_entries_count,
  p.metadata
FROM projects p
LEFT JOIN workflow_steps ws ON p.id = ws.project_id
LEFT JOIN documentation d ON p.id = d.project_id
LEFT JOIN knowledge_base kb ON p.id = kb.project_id
GROUP BY p.id, p.name, p.description, p.type, p.status, p.created_at, p.updated_at, p.metadata
ORDER BY p.updated_at DESC;

-- 12. Verify setup
SELECT 
  '🎉 RAG Database Setup Complete!' as status,
  (SELECT COUNT(*) FROM projects) as projects_count,
  (SELECT COUNT(*) FROM knowledge_base) as knowledge_entries,
  CASE 
    WHEN EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') 
    THEN '✅ Vector extension enabled'
    ELSE '❌ Vector extension missing'
  END as vector_status,
  CASE
    WHEN EXISTS (SELECT 1 FROM pg_proc WHERE proname = 'match_documents')
    THEN '✅ Vector search function ready'
    ELSE '❌ Vector search function missing'
  END as search_function_status;

-- 13. Show available extensions
SELECT 
  extname as extension_name,
  extversion as version
FROM pg_extension 
WHERE extname IN ('uuid-ossp', 'pgcrypto', 'vector')
ORDER BY extname;

-- 14. Show table information
SELECT 
  table_name,
  column_name,
  data_type,
  is_nullable
FROM information_schema.columns 
WHERE table_schema = 'public' 
  AND table_name IN ('projects', 'workflow_steps', 'documentation', 'knowledge_base')
ORDER BY table_name, ordinal_position;