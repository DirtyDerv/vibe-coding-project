#!/usr/bin/env python3
"""
RAG Database Setup Script
Sets up the Supabase database for AI workspace with vector search capabilities
"""

import os
import sys
from pathlib import Path
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RAGDatabaseSetup:
    def __init__(self):
        self.db_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'postgres',
            'user': 'postgres',
            'password': os.getenv('POSTGRES_PASSWORD', 'your-super-secret-and-long-postgres-password')
        }
    
    def connect_db(self):
        """Connect to PostgreSQL database"""
        try:
            conn = psycopg2.connect(**self.db_config)
            conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return None
    
    def create_extensions(self, conn):
        """Create required extensions"""
        cursor = conn.cursor()
        
        extensions = [
            'uuid-ossp',
            'pgcrypto', 
            'vector'
        ]
        
        for ext in extensions:
            try:
                cursor.execute(f'CREATE EXTENSION IF NOT EXISTS "{ext}";')
                logger.info(f"✅ Extension '{ext}' created/verified")
            except Exception as e:
                logger.error(f"❌ Failed to create extension '{ext}': {e}")
        
        cursor.close()
    
    def create_tables(self, conn):
        """Create RAG database tables"""
        cursor = conn.cursor()
        
        # Projects table
        projects_sql = """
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
        """
        
        # Workflow steps table
        workflow_sql = """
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
        """
        
        # Documentation table
        docs_sql = """
        CREATE TABLE IF NOT EXISTS documentation (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
            title VARCHAR(255) NOT NULL,
            content TEXT NOT NULL,
            doc_type VARCHAR(50) DEFAULT 'general',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            metadata JSONB DEFAULT '{}'
        );
        """
        
        # Knowledge base table with vectors
        knowledge_sql = """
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
        """
        
        tables = [
            ("projects", projects_sql),
            ("workflow_steps", workflow_sql),
            ("documentation", docs_sql),
            ("knowledge_base", knowledge_sql)
        ]
        
        for table_name, sql in tables:
            try:
                cursor.execute(sql)
                logger.info(f"✅ Table '{table_name}' created/verified")
            except Exception as e:
                logger.error(f"❌ Failed to create table '{table_name}': {e}")
        
        cursor.close()
    
    def create_indexes(self, conn):
        """Create performance indexes"""
        cursor = conn.cursor()
        
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);",
            "CREATE INDEX IF NOT EXISTS idx_projects_type ON projects(type);",
            "CREATE INDEX IF NOT EXISTS idx_workflow_steps_project_id ON workflow_steps(project_id);",
            "CREATE INDEX IF NOT EXISTS idx_workflow_steps_timestamp ON workflow_steps(timestamp);",
            "CREATE INDEX IF NOT EXISTS idx_documentation_project_id ON documentation(project_id);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_base_project_id ON knowledge_base(project_id);",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_base_content_type ON knowledge_base(content_type);",
        ]
        
        # Vector index (only if vector extension is available)
        try:
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_base_embedding ON knowledge_base USING hnsw (embedding_vector vector_cosine_ops);")
            logger.info("✅ Vector similarity index created")
        except Exception as e:
            logger.warning(f"⚠️  Vector index not created (vector extension may not be available): {e}")
        
        for idx_sql in indexes:
            try:
                cursor.execute(idx_sql)
                logger.info("✅ Index created")
            except Exception as e:
                logger.error(f"❌ Failed to create index: {e}")
        
        cursor.close()
    
    def create_functions(self, conn):
        """Create utility functions"""
        cursor = conn.cursor()
        
        # Vector similarity search function
        match_docs_sql = """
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
        """
        
        try:
            cursor.execute(match_docs_sql)
            logger.info("✅ Vector search function created")
        except Exception as e:
            logger.error(f"❌ Failed to create vector search function: {e}")
        
        cursor.close()
    
    def insert_sample_data(self, conn):
        """Insert initial sample data"""
        cursor = conn.cursor()
        
        # Insert sample projects
        projects_data = [
            ("AI Workspace Setup", "Multi-profile VS Code workspace with AI assistance", "workspace", "active"),
            ("Supabase RAG Setup", "Vector database configuration for RAG functionality", "infrastructure", "active")
        ]
        
        for name, desc, proj_type, status in projects_data:
            try:
                cursor.execute("""
                    INSERT INTO projects (name, description, type, status) 
                    VALUES (%s, %s, %s, %s) 
                    ON CONFLICT (name) DO NOTHING;
                """, (name, desc, proj_type, status))
                logger.info(f"✅ Project '{name}' inserted")
            except Exception as e:
                logger.error(f"❌ Failed to insert project '{name}': {e}")
        
        # Insert sample knowledge (without embeddings for now)
        knowledge_data = [
            ("RAG System Overview", "This system uses vector embeddings to store and retrieve relevant context for AI conversations. It supports both Google Gemini and Claude AI providers.", "documentation", "gemini"),
            ("Vector Search Guide", "Use the match_documents function to find similar content. Pass a query embedding and get back ranked results based on cosine similarity.", "documentation", "gemini"),
            ("AI Workspace Setup", "The workspace includes profile detection, automatic switching, and continuous workflow tracking with RAG capabilities.", "documentation", "gemini")
        ]
        
        for title, content, content_type, ai_provider in knowledge_data:
            try:
                cursor.execute("""
                    INSERT INTO knowledge_base (title, content, content_type, ai_provider, metadata) 
                    VALUES (%s, %s, %s, %s, %s);
                """, (title, content, content_type, ai_provider, '{"source": "setup"}'))
                logger.info(f"✅ Knowledge entry '{title}' inserted")
            except Exception as e:
                logger.error(f"❌ Failed to insert knowledge entry '{title}': {e}")
        
        cursor.close()
    
    def verify_setup(self, conn):
        """Verify the database setup"""
        cursor = conn.cursor()
        
        try:
            # Check extensions
            cursor.execute("SELECT extname FROM pg_extension WHERE extname IN ('uuid-ossp', 'pgcrypto', 'vector');")
            extensions = [row[0] for row in cursor.fetchall()]
            
            # Check tables
            cursor.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('projects', 'workflow_steps', 'documentation', 'knowledge_base');
            """)
            tables = [row[0] for row in cursor.fetchall()]
            
            # Check data
            cursor.execute("SELECT COUNT(*) FROM projects;")
            project_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM knowledge_base;")
            knowledge_count = cursor.fetchone()[0]
            
            # Print summary
            print("\\n" + "="*60)
            print("🎉 RAG DATABASE SETUP COMPLETE!")
            print("="*60)
            print(f"📦 Extensions: {', '.join(extensions)}")
            print(f"🗄️  Tables: {', '.join(tables)}")
            print(f"📊 Projects: {project_count}")
            print(f"🧠 Knowledge entries: {knowledge_count}")
            print("\\n🔗 Access URLs:")
            print("   - Supabase Studio: http://localhost:3001")
            print("   - Database: localhost:5432 (postgres/postgres)")
            print("\\n✅ Ready for AI-powered workflow tracking!")
            print("="*60)
            
        except Exception as e:
            logger.error(f"❌ Verification failed: {e}")
        
        cursor.close()
    
    def setup_database(self):
        """Complete database setup process"""
        logger.info("🚀 Starting RAG database setup...")
        
        conn = self.connect_db()
        if not conn:
            logger.error("❌ Cannot connect to database")
            return False
        
        try:
            self.create_extensions(conn)
            self.create_tables(conn)
            self.create_indexes(conn)
            self.create_functions(conn)
            self.insert_sample_data(conn)
            self.verify_setup(conn)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Setup failed: {e}")
            return False
        finally:
            conn.close()

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Setup RAG Database")
    parser.add_argument('--host', default='localhost', help='Database host')
    parser.add_argument('--port', type=int, default=5432, help='Database port')
    parser.add_argument('--user', default='postgres', help='Database user')
    parser.add_argument('--password', help='Database password')
    
    args = parser.parse_args()
    
    # Override defaults if provided
    if args.password:
        os.environ['POSTGRES_PASSWORD'] = args.password
    
    setup = RAGDatabaseSetup()
    if args.host != 'localhost':
        setup.db_config['host'] = args.host
    if args.port != 5432:
        setup.db_config['port'] = args.port
    if args.user != 'postgres':
        setup.db_config['user'] = args.user
    
    success = setup.setup_database()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()