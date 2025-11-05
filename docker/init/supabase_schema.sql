-- Supabase Database Schema for RAG and Project Documentation
-- This schema supports project tracking, workflow documentation, and RAG functionality

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Projects table - stores high-level project information
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    profile_type VARCHAR(100) NOT NULL, -- web-development, data-science, etc.
    repository_url VARCHAR(500),
    github_repo VARCHAR(255), -- owner/repo format
    status VARCHAR(50) DEFAULT 'active', -- active, completed, archived, failed
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    
    -- Project metadata
    technologies JSONB, -- array of technologies used
    team_members JSONB, -- array of team members
    tags JSONB, -- array of tags for categorization
    
    -- Outcome tracking
    success_metrics JSONB, -- defined success criteria
    actual_outcomes JSONB, -- actual results achieved
    lessons_learned TEXT,
    next_steps TEXT,
    
    -- RAG support
    embedding vector(1536), -- for semantic search
    summary TEXT -- AI-generated project summary
);

-- Workflow steps table - tracks individual actions and decisions
CREATE TABLE IF NOT EXISTS workflow_steps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    profile_type VARCHAR(100) NOT NULL,
    
    -- Step details
    action_type VARCHAR(100) NOT NULL, -- setup, coding, testing, deployment, etc.
    title VARCHAR(255) NOT NULL,
    description TEXT,
    commands_executed JSONB, -- array of commands run
    files_created JSONB, -- array of files created/modified
    files_modified JSONB,
    
    -- Context and reasoning
    reasoning TEXT, -- why this step was taken
    ai_assistance_used BOOLEAN DEFAULT FALSE,
    ai_prompts JSONB, -- prompts used with AI
    
    -- Outcomes
    status VARCHAR(50) DEFAULT 'completed', -- in-progress, completed, failed, skipped
    duration_minutes INTEGER,
    errors_encountered TEXT,
    solutions_applied TEXT,
    
    -- Timestamps
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    
    -- RAG support
    embedding vector(1536),
    
    UNIQUE(project_id, step_number)
);

-- Documentation table - stores all project documentation
CREATE TABLE IF NOT EXISTS documentation (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    
    -- Document details
    doc_type VARCHAR(100) NOT NULL, -- readme, api-docs, user-guide, technical-spec, etc.
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    format VARCHAR(50) DEFAULT 'markdown', -- markdown, html, rst, etc.
    
    -- Metadata
    auto_generated BOOLEAN DEFAULT FALSE,
    template_used VARCHAR(100),
    profile_specific BOOLEAN DEFAULT TRUE,
    
    -- Version control
    version INTEGER DEFAULT 1,
    changelog TEXT,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- RAG support
    embedding vector(1536),
    
    -- Search optimization
    search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || content)) STORED
);

-- Knowledge base table - for RAG learning from past projects
CREATE TABLE IF NOT EXISTS knowledge_base (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Content
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    content_type VARCHAR(100), -- solution, pattern, best-practice, troubleshooting, etc.
    
    -- Context
    profile_types JSONB, -- which profiles this applies to
    technologies JSONB, -- relevant technologies
    difficulty_level VARCHAR(50), -- beginner, intermediate, advanced
    
    -- Provenance
    source_project_id UUID REFERENCES projects(id),
    source_type VARCHAR(100), -- derived, manual, imported, ai-generated
    confidence_score FLOAT DEFAULT 1.0,
    
    -- Usage tracking
    usage_count INTEGER DEFAULT 0,
    last_used_at TIMESTAMP WITH TIME ZONE,
    effectiveness_rating FLOAT, -- 1.0 to 5.0
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- RAG support
    embedding vector(1536),
    search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || content)) STORED
);

-- Profile metrics table - tracks performance and patterns by profile
CREATE TABLE IF NOT EXISTS profile_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_type VARCHAR(100) NOT NULL,
    
    -- Time period
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    
    -- Metrics
    projects_completed INTEGER DEFAULT 0,
    projects_failed INTEGER DEFAULT 0,
    avg_completion_time_hours FLOAT,
    most_used_technologies JSONB,
    common_patterns JSONB,
    frequent_issues JSONB,
    
    -- Success rates
    success_rate FLOAT,
    ai_assistance_rate FLOAT,
    documentation_completeness FLOAT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(profile_type, period_start, period_end)
);

-- GitHub integration table - tracks GitHub-specific data
CREATE TABLE IF NOT EXISTS github_integration (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    
    -- Repository info
    owner VARCHAR(255) NOT NULL,
    repo VARCHAR(255) NOT NULL,
    full_name VARCHAR(512) NOT NULL, -- owner/repo
    
    -- GitHub data
    github_id BIGINT,
    default_branch VARCHAR(100) DEFAULT 'main',
    visibility VARCHAR(20) DEFAULT 'private', -- public, private
    
    -- Statistics
    stars INTEGER DEFAULT 0,
    forks INTEGER DEFAULT 0,
    issues_count INTEGER DEFAULT 0,
    pull_requests_count INTEGER DEFAULT 0,
    
    -- Tracking
    last_sync_at TIMESTAMP WITH TIME ZONE,
    sync_status VARCHAR(50) DEFAULT 'pending', -- pending, synced, error
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(project_id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_projects_profile_type ON projects(profile_type);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_profile_type ON workflow_steps(profile_type);
CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);
CREATE INDEX IF NOT EXISTS idx_documentation_doc_type ON documentation(doc_type);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_profile_types ON knowledge_base USING GIN(profile_types);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_technologies ON knowledge_base USING GIN(technologies);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_search ON knowledge_base USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_documentation_search ON documentation USING GIN(search_vector);

-- Create vector similarity search indexes (for RAG)
CREATE INDEX IF NOT EXISTS idx_projects_embedding ON projects USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_workflow_steps_embedding ON workflow_steps USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_documentation_embedding ON documentation USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_knowledge_base_embedding ON knowledge_base USING ivfflat (embedding vector_cosine_ops);

-- Functions for automatic timestamping
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for automatic timestamping
CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_documentation_updated_at BEFORE UPDATE ON documentation FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_knowledge_base_updated_at BEFORE UPDATE ON knowledge_base FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_github_integration_updated_at BEFORE UPDATE ON github_integration FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Row Level Security (RLS) policies
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE documentation ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_base ENABLE ROW LEVEL SECURITY;
ALTER TABLE profile_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE github_integration ENABLE ROW LEVEL SECURITY;

-- Example RLS policies (adjust based on your authentication setup)
CREATE POLICY "Users can manage their own projects" ON projects
    FOR ALL USING (auth.uid()::text = user_id OR user_id IS NULL);

-- Initial data seeding
INSERT INTO knowledge_base (title, content, content_type, profile_types, technologies, difficulty_level, source_type) VALUES
('Setting up a new React project', 'Use create-react-app or Vite for modern React projects. Vite is faster for development.', 'best-practice', '["web-development"]', '["React", "JavaScript", "TypeScript"]', 'beginner', 'manual'),
('Python virtual environment best practices', 'Always use virtual environments for Python projects. Use venv or conda depending on your needs.', 'best-practice', '["data-science", "software-engineering", "ai-ml"]', '["Python"]', 'beginner', 'manual'),
('Docker multi-stage builds', 'Use multi-stage builds to reduce image size and improve security in production.', 'pattern', '["devops-cloud"]', '["Docker"]', 'intermediate', 'manual'),
('API documentation standards', 'Use OpenAPI/Swagger for REST APIs. Include examples and error responses.', 'best-practice', '["web-development", "software-engineering"]', '["REST", "API"]', 'intermediate', 'manual');

-- Views for common queries
CREATE VIEW project_summary AS
SELECT 
    p.id,
    p.name,
    p.profile_type,
    p.status,
    p.created_at,
    p.completed_at,
    EXTRACT(EPOCH FROM (COALESCE(p.completed_at, NOW()) - p.created_at))/3600 AS duration_hours,
    COUNT(ws.id) as workflow_steps_count,
    COUNT(d.id) as documentation_count,
    gi.full_name as github_repo
FROM projects p
LEFT JOIN workflow_steps ws ON p.id = ws.project_id
LEFT JOIN documentation d ON p.id = d.project_id
LEFT JOIN github_integration gi ON p.id = gi.project_id
GROUP BY p.id, gi.full_name;

COMMENT ON TABLE projects IS 'Main projects table tracking all development projects across profiles';
COMMENT ON TABLE workflow_steps IS 'Detailed workflow tracking for each project step';
COMMENT ON TABLE documentation IS 'All project documentation with RAG support';
COMMENT ON TABLE knowledge_base IS 'Accumulated knowledge for RAG and learning';
COMMENT ON TABLE profile_metrics IS 'Performance metrics by development profile';
COMMENT ON TABLE github_integration IS 'GitHub repository integration and tracking';