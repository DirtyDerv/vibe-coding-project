# RAG Database Setup Guide

## Current Status
✅ **Docker Supabase stack is running**
✅ **Database is healthy** 
✅ **Supabase Studio is accessible** at http://localhost:3001
⚠️ **Some services are restarting** (auth, rest, storage, analytics)

## Manual Setup Steps (Recommended)

### Step 1: Access Supabase Studio
1. Open Supabase Studio at: **http://localhost:3001**
2. You should see the Supabase dashboard

### Step 2: Execute SQL Setup
1. In Supabase Studio, navigate to the **SQL Editor** (left sidebar)
2. Copy and paste the entire contents of `setup_rag_manual.sql` into the SQL editor
3. Click **Run** to execute the script
4. You should see success messages for each table creation

### Step 3: Verify Setup
Run the verification script:
```powershell
cd "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding"
python scripts\verify_rag_setup.py
```

## What the Setup Creates

### 🗄️ **Database Tables**
- **`projects`** - Store project information with metadata
- **`workflow_steps`** - Track development steps and outcomes  
- **`documentation`** - Project documentation and guides
- **`knowledge_base`** - Vector embeddings for RAG search

### 🔍 **Vector Search Function**
- **`match_documents()`** - Semantic similarity search
- Uses cosine similarity with pgvector extension
- Configurable threshold and result limits

### 📊 **Sample Data**
- 2 initial projects (AI Workspace Setup, Supabase RAG Database)
- 4 knowledge base entries with setup documentation
- Example workflow tracking entries

### 🚀 **Key Features**
- **Vector embeddings** for semantic search (1536 dimensions for Gemini)
- **Project overview** view with aggregated counts
- **Performance indexes** for fast queries
- **UUID primary keys** for scalability
- **JSONB metadata** for flexible data storage

## Alternative: Wait for Services
If you prefer to wait for all services to stabilize:

1. Monitor service status:
   ```powershell
   cd "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding\docker"
   docker-compose ps
   ```

2. When all services show "Up" status, run:
   ```powershell
   cd "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding"
   python scripts\simple_rag_setup.py
   ```

## Next Steps After Setup

### 1. Test Vector Search
Once the database is set up, you can test the vector search functionality:

```python
from scripts.workflow_tracker import WorkflowTracker

tracker = WorkflowTracker()
# Test embedding generation
result = tracker.search_similar_knowledge("How to set up RAG database")
print(result)
```

### 2. Start Tracking Workflows
Begin using the workflow tracker in your development:

```python
tracker = WorkflowTracker()
tracker.track_step(
    project_name="My New Project",
    step_type="setup",
    description="Created new React application",
    outcome="Successfully initialized with TypeScript"
)
```

### 3. Add Your Projects
Add your existing projects to the database:

```python
# Through Supabase Studio or via the workflow tracker
tracker.ensure_project("My Web App", "React + TypeScript application", "web-app")
```

## Troubleshooting

### If Studio Won't Load
- Check if port 3001 is accessible: http://localhost:3001
- Restart the studio service: `docker-compose restart studio`

### If SQL Execution Fails
- Ensure the database service is healthy: `docker-compose ps`
- Check logs: `docker-compose logs db`

### If Vector Extension Missing
- The setup script includes vector extension installation
- Verify with: `SELECT * FROM pg_extension WHERE extname = 'vector';`

## Service Status Commands

```powershell
# Check all service status
docker-compose ps

# Restart specific services
docker-compose restart auth rest storage

# View logs for troubleshooting
docker-compose logs auth
docker-compose logs rest
```

---

**💡 Tip**: The manual SQL setup is more reliable while services are stabilizing. Once everything is running smoothly, the automated Python scripts will work perfectly for ongoing operations.