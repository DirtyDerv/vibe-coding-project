-- Initialize Supabase with RAG capabilities
-- This script sets up the database for AI workspace with vector search

-- Create necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Create custom types for better organization
CREATE TYPE project_status AS ENUM ('active', 'completed', 'paused', 'archived');
CREATE TYPE content_type AS ENUM ('code', 'documentation', 'error', 'solution', 'workflow');
CREATE TYPE ai_provider AS ENUM ('gemini', 'claude', 'openai', 'other');

-- Core projects table
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    type VARCHAR(100) DEFAULT 'general',
    status project_status DEFAULT 'active',
    github_repo VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    final_outcome TEXT,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Workflow steps for tracking development process
CREATE TABLE IF NOT EXISTS workflow_steps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    step_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    code_changes TEXT[], -- Array of file paths or change descriptions
    outcome TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    ai_provider ai_provider DEFAULT 'gemini'
);

-- Documentation storage
CREATE TABLE IF NOT EXISTS documentation (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    type content_type DEFAULT 'documentation',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Knowledge base with vector embeddings for RAG
CREATE TABLE IF NOT EXISTS knowledge_base (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(255),
    content TEXT NOT NULL,
    content_type content_type DEFAULT 'code',
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    embedding_vector vector(1536), -- Standard embedding size
    ai_provider ai_provider DEFAULT 'gemini',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Profile usage metrics
CREATE TABLE IF NOT EXISTS profile_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_name VARCHAR(100) NOT NULL,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    activation_count INTEGER DEFAULT 1,
    total_time_used INTERVAL DEFAULT '0 minutes',
    last_used TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    effectiveness_score FLOAT DEFAULT 0.0, -- 0-10 score
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- GitHub integration tracking
CREATE TABLE IF NOT EXISTS github_integration (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    repo_name VARCHAR(255) NOT NULL,
    repo_url VARCHAR(500),
    last_sync TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    sync_status VARCHAR(50) DEFAULT 'active',
    commit_count INTEGER DEFAULT 0,
    pr_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at);
CREATE INDEX IF NOT EXISTS idx_projects_type ON projects(type);

CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_timestamp ON workflow_steps(timestamp);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_type ON workflow_steps(step_type);

CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);
CREATE INDEX IF NOT EXISTS idx_documentation_type ON documentation(type);

CREATE INDEX IF NOT EXISTS idx_knowledge_base_project_id ON knowledge_base(project_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_content_type ON knowledge_base(content_type);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_created_at ON knowledge_base(created_at);

-- Vector similarity search index (HNSW for better performance)
CREATE INDEX IF NOT EXISTS idx_knowledge_base_embedding_vector 
ON knowledge_base USING hnsw (embedding_vector vector_cosine_ops) WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_profile_metrics_profile ON profile_metrics(profile_name);
CREATE INDEX IF NOT EXISTS idx_profile_metrics_project ON profile_metrics(project_id);

CREATE INDEX IF NOT EXISTS idx_github_integration_project ON github_integration(project_id);

-- Create function for vector similarity search
CREATE OR REPLACE FUNCTION match_documents(
  query_embedding vector(1536),
  match_threshold float DEFAULT 0.7,
  match_count int DEFAULT 5
)
RETURNS TABLE (
  id uuid,
  title text,
  content text,
  content_type content_type,
  project_id uuid,
  similarity float,
  metadata jsonb
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    kb.id,
    kb.title,
    kb.content,
    kb.content_type,
    kb.project_id,
    1 - (kb.embedding_vector <=> query_embedding) AS similarity,
    kb.metadata
  FROM knowledge_base kb
  WHERE kb.embedding_vector IS NOT NULL
    AND 1 - (kb.embedding_vector <=> query_embedding) > match_threshold
  ORDER BY kb.embedding_vector <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Function to get project summary with all related data
CREATE OR REPLACE FUNCTION get_project_summary(project_uuid uuid)
RETURNS TABLE (
  project_name text,
  project_description text,
  project_status project_status,
  workflow_count bigint,
  doc_count bigint,
  knowledge_count bigint,
  created_at timestamp with time zone,
  last_activity timestamp with time zone
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    p.name,
    p.description,
    p.status,
    (SELECT COUNT(*) FROM workflow_steps ws WHERE ws.project_id = p.id),
    (SELECT COUNT(*) FROM documentation d WHERE d.project_id = p.id),
    (SELECT COUNT(*) FROM knowledge_base kb WHERE kb.project_id = p.id),
    p.created_at,
    GREATEST(
      p.updated_at,
      COALESCE((SELECT MAX(timestamp) FROM workflow_steps ws WHERE ws.project_id = p.id), p.created_at),
      COALESCE((SELECT MAX(updated_at) FROM documentation d WHERE d.project_id = p.id), p.created_at)
    ) as last_activity
  FROM projects p
  WHERE p.id = project_uuid;
END;
$$;

-- Function to update project updated_at timestamp
CREATE OR REPLACE FUNCTION update_project_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  UPDATE projects SET updated_at = NOW() WHERE id = NEW.project_id;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers to automatically update project timestamps
CREATE TRIGGER update_project_on_workflow_insert
  AFTER INSERT ON workflow_steps
  FOR EACH ROW EXECUTE FUNCTION update_project_timestamp();

CREATE TRIGGER update_project_on_doc_insert
  AFTER INSERT ON documentation
  FOR EACH ROW EXECUTE FUNCTION update_project_timestamp();

CREATE TRIGGER update_project_on_knowledge_insert
  AFTER INSERT ON knowledge_base
  FOR EACH ROW EXECUTE FUNCTION update_project_timestamp();

-- Enable Row Level Security (RLS) for better security
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE documentation ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_base ENABLE ROW LEVEL SECURITY;
ALTER TABLE profile_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE github_integration ENABLE ROW LEVEL SECURITY;

-- Create policies (for now, allow all operations - you can restrict later)
CREATE POLICY "Allow all operations on projects" ON projects FOR ALL USING (true);
CREATE POLICY "Allow all operations on workflow_steps" ON workflow_steps FOR ALL USING (true);
CREATE POLICY "Allow all operations on documentation" ON documentation FOR ALL USING (true);
CREATE POLICY "Allow all operations on knowledge_base" ON knowledge_base FOR ALL USING (true);
CREATE POLICY "Allow all operations on profile_metrics" ON profile_metrics FOR ALL USING (true);
CREATE POLICY "Allow all operations on github_integration" ON github_integration FOR ALL USING (true);

-- Insert initial sample data
INSERT INTO projects (name, description, type, status) VALUES
('AI Workspace Setup', 'Multi-profile VS Code workspace with AI assistance and RAG capabilities', 'workspace', 'active'),
('Supabase RAG Database', 'Vector database setup for retrieval-augmented generation', 'infrastructure', 'active')
ON CONFLICT (name) DO NOTHING;

-- Insert initial knowledge base entries
INSERT INTO knowledge_base (title, content, content_type, ai_provider, metadata) VALUES
('Vector Search Setup', 'This database supports vector similarity search using pgvector extension with cosine distance. Embeddings are generated using Google Gemini or Anthropic Claude APIs.', 'documentation', 'gemini', '{"tags": ["setup", "vectors", "search"]}'),
('AI Provider Integration', 'The workspace supports both Google Gemini (gemini-1.5-pro) and Anthropic Claude (claude-3-5-sonnet) for text generation, code analysis, and embedding generation.', 'documentation', 'gemini', '{"tags": ["ai", "integration", "providers"]}'),
('RAG Workflow', 'Retrieval-Augmented Generation workflow: 1) Store project knowledge as embeddings, 2) Query similar content using vector search, 3) Provide context to AI for better responses.', 'workflow', 'gemini', '{"tags": ["rag", "workflow", "process"]}')
ON CONFLICT DO NOTHING;

-- Create a view for easy project overview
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
  gi.repo_name,
  gi.repo_url
FROM projects p
LEFT JOIN workflow_steps ws ON p.id = ws.project_id
LEFT JOIN documentation d ON p.id = d.project_id
LEFT JOIN knowledge_base kb ON p.id = kb.project_id
LEFT JOIN github_integration gi ON p.id = gi.project_id
GROUP BY p.id, p.name, p.description, p.type, p.status, p.created_at, p.updated_at, gi.repo_name, gi.repo_url
ORDER BY p.updated_at DESC;

-- Grant necessary permissions
GRANT USAGE ON SCHEMA public TO postgres, authenticator, anon, authenticated, service_role;
GRANT ALL ON ALL TABLES IN SCHEMA public TO postgres, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO anon;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO postgres, authenticated, service_role;

-- Show setup completion
SELECT 
  'RAG Database Setup Complete!' as status,
  COUNT(*) as projects_created,
  (SELECT COUNT(*) FROM knowledge_base) as knowledge_entries,
  'Vector search enabled with ' || (
    CASE 
      WHEN EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') 
      THEN 'pgvector extension' 
      ELSE 'NO VECTOR SUPPORT' 
    END
  ) as vector_status
FROM projects;