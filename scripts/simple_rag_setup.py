#!/usr/bin/env python3
"""
Simple RAG Database Setup using Supabase Client
Sets up the database for AI workspace using Supabase Python client
"""

import os
import sys
import json
import logging
from pathlib import Path

# Try to import supabase
try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    print("❌ Supabase client not available. Install with: pip install supabase")
    SUPABASE_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SimpleRAGSetup:
    def __init__(self):
        self.supabase_url = "http://localhost:8000"
        self.supabase_key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImV4cCI6MTk4MzgxMjk5Nn0.EGIM96RAZx35lJzdJsyH-qQwv8Hdp7fsn3W0YpN81IU"
        self.client = None
    
    def connect(self):
        """Connect to Supabase"""
        if not SUPABASE_AVAILABLE:
            return False
            
        try:
            self.client = create_client(self.supabase_url, self.supabase_key)
            logger.info("✅ Connected to Supabase")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect to Supabase: {e}")
            return False
    
    def create_tables_with_sql(self):
        """Create tables using SQL through Supabase"""
        if not self.client:
            return False
        
        # Simple tables without vector for now
        tables_sql = """
        -- Enable extensions
        CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
        
        -- Projects table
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
        
        -- Workflow steps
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
        
        -- Simple knowledge base (we'll add vectors later)
        CREATE TABLE IF NOT EXISTS knowledge_base (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            title VARCHAR(255),
            content TEXT NOT NULL,
            content_type VARCHAR(50) DEFAULT 'general',
            project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
            ai_provider VARCHAR(50) DEFAULT 'gemini',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            metadata JSONB DEFAULT '{}'
        );
        
        -- Create indexes
        CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
        CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);
        CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);
        CREATE INDEX IF NOT EXISTS idx_knowledge_base_project_id ON knowledge_base(project_id);
        """
        
        try:
            result = self.client.rpc('exec_sql', {'sql': tables_sql}).execute()
            logger.info("✅ Tables created successfully")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create tables: {e}")
            # Try creating tables one by one using the REST API
            return self.create_tables_individually()
    
    def create_tables_individually(self):
        """Create tables using individual Supabase operations"""
        try:
            # Check if we can access the projects table
            result = self.client.table('projects').select('*').limit(1).execute()
            logger.info("✅ Tables already exist or accessible")
            return True
        except Exception as e:
            logger.warning(f"⚠️  Cannot access tables directly: {e}")
            logger.info("💡 Tables may need to be created via Supabase Studio")
            return False
    
    def insert_sample_data(self):
        """Insert sample data into tables"""
        if not self.client:
            return False
        
        try:
            # Insert sample projects
            projects_data = [
                {
                    "name": "AI Workspace Setup",
                    "description": "Multi-profile VS Code workspace with AI assistance",
                    "type": "workspace",
                    "status": "active",
                    "metadata": {"source": "setup"}
                },
                {
                    "name": "Supabase RAG Setup", 
                    "description": "Vector database configuration for RAG functionality",
                    "type": "infrastructure",
                    "status": "active",
                    "metadata": {"source": "setup"}
                }
            ]
            
            for project in projects_data:
                try:
                    result = self.client.table('projects').upsert(project).execute()
                    logger.info(f"✅ Project '{project['name']}' inserted")
                except Exception as e:
                    logger.warning(f"⚠️  Project '{project['name']}' may already exist: {e}")
            
            # Insert sample knowledge
            knowledge_data = [
                {
                    "title": "RAG System Overview",
                    "content": "This system uses vector embeddings to store and retrieve relevant context for AI conversations. It supports both Google Gemini and Claude AI providers.",
                    "content_type": "documentation",
                    "ai_provider": "gemini",
                    "metadata": {"source": "setup", "tags": ["rag", "overview"]}
                },
                {
                    "title": "AI Workspace Features",
                    "content": "The workspace includes automatic profile detection, workflow tracking, and continuous learning through RAG. Supports web development, data science, and other development profiles.",
                    "content_type": "documentation", 
                    "ai_provider": "gemini",
                    "metadata": {"source": "setup", "tags": ["workspace", "features"]}
                }
            ]
            
            for knowledge in knowledge_data:
                try:
                    result = self.client.table('knowledge_base').insert(knowledge).execute()
                    logger.info(f"✅ Knowledge '{knowledge['title']}' inserted")
                except Exception as e:
                    logger.warning(f"⚠️  Knowledge '{knowledge['title']}' insertion failed: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to insert sample data: {e}")
            return False
    
    def verify_setup(self):
        """Verify the database setup"""
        if not self.client:
            return False
        
        try:
            # Check projects
            projects = self.client.table('projects').select('*').execute()
            project_count = len(projects.data) if projects.data else 0
            
            # Check knowledge base
            knowledge = self.client.table('knowledge_base').select('*').execute()
            knowledge_count = len(knowledge.data) if knowledge.data else 0
            
            # Print summary
            print("\\n" + "="*60)
            print("🎉 RAG DATABASE SETUP COMPLETE!")
            print("="*60)
            print(f"📊 Projects: {project_count}")
            print(f"🧠 Knowledge entries: {knowledge_count}")
            print("\\n🔗 Access URLs:")
            print("   - Supabase Studio: http://localhost:3001")
            print("   - Supabase API: http://localhost:8000")
            print("   - Database: localhost:5432")
            print("\\n✅ Ready for AI-powered workflow tracking!")
            print("\\n💡 To add vector search capabilities:")
            print("   1. Open Supabase Studio (http://localhost:3001)")
            print("   2. Go to SQL Editor")
            print("   3. Run: CREATE EXTENSION IF NOT EXISTS vector;")
            print("   4. Add vector column: ALTER TABLE knowledge_base ADD COLUMN embedding_vector vector(1536);")
            print("="*60)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Verification failed: {e}")
            return False
    
    def setup_database(self):
        """Run complete setup process"""
        logger.info("🚀 Starting simple RAG database setup...")
        
        if not self.connect():
            return False
        
        success = True
        success &= self.create_tables_with_sql()
        success &= self.insert_sample_data()
        success &= self.verify_setup()
        
        return success

def main():
    if not SUPABASE_AVAILABLE:
        print("❌ Please install supabase client: pip install supabase")
        return False
    
    setup = SimpleRAGSetup()
    success = setup.setup_database()
    
    if not success:
        print("\\n⚠️  Setup had some issues, but basic structure should be working.")
        print("💡 Try accessing Supabase Studio at http://localhost:3001 to complete setup manually.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)