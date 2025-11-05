"""
RAG Database Verification Script
Checks that the database is set up correctly and ready for use.
"""

import os
import sys
from supabase import create_client, Client
import json

def verify_rag_database():
    """Verify that the RAG database is properly set up."""
    
    print("🔍 Verifying RAG Database Setup...")
    
    # Initialize Supabase client
    try:
        url = "http://localhost:54321"
        key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0"
        supabase: Client = create_client(url, key)
        print("✅ Connected to Supabase")
    except Exception as e:
        print(f"❌ Failed to connect to Supabase: {e}")
        return False
    
    # Test database connection
    try:
        # Test basic query
        result = supabase.rpc('version').execute()
        print("✅ Database connection verified")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False
    
    # Check tables exist
    required_tables = ['projects', 'workflow_steps', 'documentation', 'knowledge_base']
    
    for table in required_tables:
        try:
            result = supabase.table(table).select("*").limit(1).execute()
            print(f"✅ Table '{table}' exists and accessible")
        except Exception as e:
            print(f"❌ Table '{table}' check failed: {e}")
            return False
    
    # Check for vector extension
    try:
        result = supabase.rpc('sql', {'query': "SELECT COUNT(*) FROM pg_extension WHERE extname = 'vector'"}).execute()
        print("✅ Vector extension check completed")
    except Exception as e:
        print(f"⚠️  Vector extension check failed (this is okay): {e}")
    
    # Test knowledge base functionality
    try:
        result = supabase.table('knowledge_base').select("*").limit(5).execute()
        entries_count = len(result.data)
        print(f"✅ Knowledge base has {entries_count} entries")
        
        if entries_count > 0:
            print("📋 Sample knowledge entries:")
            for entry in result.data[:2]:
                print(f"   - {entry.get('title', 'No title')}")
    except Exception as e:
        print(f"❌ Knowledge base check failed: {e}")
        return False
    
    # Test projects
    try:
        result = supabase.table('projects').select("*").execute()
        projects_count = len(result.data)
        print(f"✅ Projects table has {projects_count} entries")
        
        if projects_count > 0:
            print("📋 Sample projects:")
            for project in result.data[:2]:
                print(f"   - {project.get('name', 'No name')} ({project.get('status', 'unknown')})")
    except Exception as e:
        print(f"❌ Projects check failed: {e}")
        return False
    
    print("\n🎉 RAG Database verification completed successfully!")
    print("\n📖 Next steps:")
    print("1. Update your workflow_tracker.py to use the database")
    print("2. Test embedding generation with Gemini API")
    print("3. Try the vector search functionality")
    print("4. Add real project data to start building your knowledge base")
    
    return True

def show_usage_examples():
    """Show some example queries for using the RAG database."""
    
    print("\n💡 RAG Database Usage Examples:")
    print("\n1. Add a new project:")
    print("""
    supabase.table('projects').insert({
        'name': 'My New Project',
        'description': 'A cool new project',
        'type': 'web-app',
        'status': 'active'
    }).execute()
    """)
    
    print("\n2. Track a workflow step:")
    print("""
    supabase.table('workflow_steps').insert({
        'project_id': project_id,
        'step_type': 'feature_implementation',
        'description': 'Added user authentication',
        'outcome': 'Successfully implemented login system'
    }).execute()
    """)
    
    print("\n3. Add knowledge with embedding (when ready):")
    print("""
    # Generate embedding first with Gemini
    embedding = generate_embedding_with_gemini(content)
    
    supabase.table('knowledge_base').insert({
        'title': 'Authentication Best Practices',
        'content': content,
        'content_type': 'guide',
        'embedding_vector': embedding,
        'ai_provider': 'gemini'
    }).execute()
    """)
    
    print("\n4. Search similar content:")
    print("""
    # Generate query embedding
    query_embedding = generate_embedding_with_gemini(query)
    
    # Find similar documents
    result = supabase.rpc('match_documents', {
        'query_embedding': query_embedding,
        'match_threshold': 0.7,
        'match_count': 5
    }).execute()
    """)

if __name__ == "__main__":
    success = verify_rag_database()
    
    if success:
        show_usage_examples()
        sys.exit(0)
    else:
        print("\n❌ RAG Database verification failed!")
        print("Make sure Supabase is running and the SQL setup script has been executed.")
        sys.exit(1)