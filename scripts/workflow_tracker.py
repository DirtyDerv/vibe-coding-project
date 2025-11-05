#!/usr/bin/env python3
"""
Workflow Tracker with Supabase RAG Integration
Tracks development workflows and creates knowledge base entries
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

# Optional imports for enhanced functionality
try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    
try:
    import anthropic
    CLAUDE_AVAILABLE = True
except ImportError:
    CLAUDE_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WorkflowTracker:
    def __init__(self, workspace_root: str = None):
        self.workspace_root = Path(workspace_root) if workspace_root else Path.cwd()
        self.local_db_path = self.workspace_root / "data" / "workflow_history.json"
        self.local_db_path.parent.mkdir(exist_ok=True)
        
        # Initialize Supabase client if available
        self.supabase_client = None
        if SUPABASE_AVAILABLE:
            self._init_supabase()
        
        # Initialize AI clients if available
        self.gemini_client = None
        self.claude_client = None
        self.ai_provider = os.getenv('DEFAULT_AI_PROVIDER', 'gemini')
        
        if GEMINI_AVAILABLE:
            self._init_gemini()
        
        if CLAUDE_AVAILABLE:
            self._init_claude()
    
    def _init_supabase(self):
        """Initialize Supabase client"""
        try:
            supabase_url = os.getenv('SUPABASE_URL', 'http://localhost:8000')
            supabase_key = os.getenv('SUPABASE_ANON_KEY', '')
            
            if supabase_key:
                self.supabase_client = create_client(supabase_url, supabase_key)
                logger.info("Supabase client initialized")
            else:
                logger.warning("Supabase key not found in environment")
        except Exception as e:
            logger.error(f"Failed to initialize Supabase: {e}")
    
    def _init_gemini(self):
        """Initialize Google Gemini client"""
        try:
            api_key = os.getenv('GOOGLE_API_KEY')
            if api_key:
                genai.configure(api_key=api_key)
                self.gemini_client = genai
                logger.info("Google Gemini client initialized")
            else:
                logger.warning("Google API key not found in environment")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")
    
    def _init_claude(self):
        """Initialize Anthropic Claude client"""
        try:
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if api_key:
                self.claude_client = anthropic.Anthropic(api_key=api_key)
                logger.info("Anthropic Claude client initialized")
            else:
                logger.warning("Anthropic API key not found in environment")
        except Exception as e:
            logger.error(f"Failed to initialize Claude: {e}")
    
    def start_project(self, project_name: str, description: str, project_type: str = "general") -> str:
        """Start tracking a new project"""
        project_data = {
            "id": self._generate_id(),
            "name": project_name,
            "description": description,
            "type": project_type,
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "workflow_steps": [],
            "github_repo": None,
            "documentation": []
        }
        
        # Save locally
        self._save_project_locally(project_data)
        
        # Save to Supabase if available
        if self.supabase_client:
            try:
                result = self.supabase_client.table('projects').insert({
                    'name': project_name,
                    'description': description,
                    'type': project_type,
                    'status': 'active'
                }).execute()
                project_data['supabase_id'] = result.data[0]['id']
                logger.info(f"Project saved to Supabase: {project_name}")
            except Exception as e:
                logger.error(f"Failed to save project to Supabase: {e}")
        
        logger.info(f"Started tracking project: {project_name}")
        return project_data['id']
    
    def log_step(self, project_id: str, step_type: str, description: str, 
                 code_changes: List[str] = None, outcome: str = None) -> bool:
        """Log a workflow step"""
        step_data = {
            "id": self._generate_id(),
            "project_id": project_id,
            "step_type": step_type,
            "description": description,
            "code_changes": code_changes or [],
            "outcome": outcome,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save locally
        project = self._load_project_locally(project_id)
        if project:
            project['workflow_steps'].append(step_data)
            project['updated_at'] = datetime.now().isoformat()
            self._save_project_locally(project)
        
        # Save to Supabase if available
        if self.supabase_client:
            try:
                self.supabase_client.table('workflow_steps').insert({
                    'project_id': project_id,
                    'step_type': step_type,
                    'description': description,
                    'code_changes': code_changes,
                    'outcome': outcome
                }).execute()
                logger.info(f"Workflow step saved to Supabase")
            except Exception as e:
                logger.error(f"Failed to save workflow step to Supabase: {e}")
        
        # Create knowledge base entry
        if (self.gemini_client or self.claude_client) and self.supabase_client:
            self._create_knowledge_entry(step_data)
        
        logger.info(f"Logged workflow step: {step_type}")
        return True
    
    def _create_knowledge_entry(self, step_data: Dict):
        """Create a knowledge base entry with embeddings"""
        try:
            # Create content for embedding
            content = f"Step: {step_data['step_type']}\n"
            content += f"Description: {step_data['description']}\n"
            if step_data['outcome']:
                content += f"Outcome: {step_data['outcome']}\n"
            if step_data['code_changes']:
                content += f"Code Changes: {', '.join(step_data['code_changes'])}\n"
            
            # Generate embedding using available AI provider
            embedding = self._generate_embedding(content)
            
            if embedding:
                # Save to knowledge base
                self.supabase_client.table('knowledge_base').insert({
                    'content': content,
                    'metadata': {
                        'project_id': step_data['project_id'],
                        'step_type': step_data['step_type'],
                        'timestamp': step_data['timestamp'],
                        'ai_provider': self.ai_provider
                    },
                    'embedding_vector': embedding
                }).execute()
                
                logger.info(f"Created knowledge base entry with {self.ai_provider} embedding")
            
        except Exception as e:
            logger.error(f"Failed to create knowledge entry: {e}")
    
    def _generate_embedding(self, text: str) -> Optional[list]:
        """Generate embedding using available AI provider"""
        try:
            if self.ai_provider == 'gemini' and self.gemini_client:
                # Use Gemini text embedding
                model = 'models/text-embedding-004'
                result = self.gemini_client.embed_content(
                    model=model,
                    content=text,
                    task_type="retrieval_document"
                )
                return result['embedding']
                
            elif self.ai_provider == 'claude' and self.claude_client:
                # Claude doesn't have direct embeddings, so we'll use a simple hash-based approach
                # In production, you'd want to use a dedicated embedding service
                import hashlib
                import json
                
                # Create a deterministic vector from text hash
                text_hash = hashlib.sha256(text.encode()).hexdigest()
                # Convert to a 1536-dimensional vector (matching typical embedding size)
                embedding = []
                for i in range(0, min(len(text_hash), 1536), 2):
                    if i + 1 < len(text_hash):
                        hex_pair = text_hash[i:i+2]
                        # Convert hex to float between -1 and 1
                        val = (int(hex_pair, 16) / 255.0) * 2 - 1
                        embedding.append(val)
                
                # Pad to 1536 dimensions if needed
                while len(embedding) < 1536:
                    embedding.append(0.0)
                
                return embedding[:1536]
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return None
    
    def complete_project(self, project_id: str, final_outcome: str, 
                        github_repo: str = None) -> bool:
        """Mark a project as completed"""
        project = self._load_project_locally(project_id)
        if not project:
            logger.error(f"Project not found: {project_id}")
            return False
        
        project['status'] = 'completed'
        project['final_outcome'] = final_outcome
        project['completed_at'] = datetime.now().isoformat()
        project['updated_at'] = datetime.now().isoformat()
        
        if github_repo:
            project['github_repo'] = github_repo
        
        # Save locally
        self._save_project_locally(project)
        
        # Update Supabase if available
        if self.supabase_client:
            try:
                self.supabase_client.table('projects').update({
                    'status': 'completed',
                    'github_repo': github_repo,
                    'final_outcome': final_outcome
                }).eq('name', project['name']).execute()
                logger.info("Project completion saved to Supabase")
            except Exception as e:
                logger.error(f"Failed to update project in Supabase: {e}")
        
        # Generate final documentation
        self._generate_project_documentation(project)
        
        logger.info(f"Completed project: {project['name']}")
        return True
    
    def _generate_project_documentation(self, project: Dict):
        """Generate comprehensive project documentation"""
        doc_content = f"# {project['name']}\\n\\n"
        doc_content += f"**Description:** {project['description']}\\n\\n"
        doc_content += f"**Type:** {project['type']}\\n"
        doc_content += f"**Status:** {project['status']}\\n"
        doc_content += f"**Created:** {project['created_at']}\\n"
        
        if project.get('completed_at'):
            doc_content += f"**Completed:** {project['completed_at']}\\n"
        
        if project.get('github_repo'):
            doc_content += f"**GitHub:** {project['github_repo']}\\n"
        
        doc_content += "\\n## Workflow Steps\\n\\n"
        
        for i, step in enumerate(project['workflow_steps'], 1):
            doc_content += f"### {i}. {step['step_type']}\\n"
            doc_content += f"**Description:** {step['description']}\\n"
            
            if step.get('outcome'):
                doc_content += f"**Outcome:** {step['outcome']}\\n"
            
            if step.get('code_changes'):
                doc_content += f"**Code Changes:** {', '.join(step['code_changes'])}\\n"
            
            doc_content += f"**Timestamp:** {step['timestamp']}\\n\\n"
        
        if project.get('final_outcome'):
            doc_content += f"\\n## Final Outcome\\n\\n{project['final_outcome']}\\n"
        
        # Save documentation locally
        docs_dir = self.workspace_root / "docs" / "projects"
        docs_dir.mkdir(parents=True, exist_ok=True)
        
        doc_file = docs_dir / f"{project['name'].replace(' ', '_').lower()}.md"
        try:
            with open(doc_file, 'w', encoding='utf-8') as f:
                f.write(doc_content)
            logger.info(f"Generated documentation: {doc_file}")
        except Exception as e:
            logger.error(f"Failed to save documentation: {e}")
        
        # Save to Supabase if available
        if self.supabase_client:
            try:
                self.supabase_client.table('documentation').insert({
                    'project_id': project['id'],
                    'content': doc_content,
                    'type': 'project_summary'
                }).execute()
                logger.info("Documentation saved to Supabase")
            except Exception as e:
                logger.error(f"Failed to save documentation to Supabase: {e}")
    
    def search_knowledge(self, query: str, limit: int = 5) -> List[Dict]:
        """Search the knowledge base using semantic similarity"""
        if not ((self.gemini_client or self.claude_client) and self.supabase_client):
            logger.warning("AI client or Supabase not available for knowledge search")
            return []
        
        try:
            # Generate query embedding
            query_embedding = self._generate_embedding(query)
            
            if not query_embedding:
                logger.warning("Failed to generate query embedding")
                return []
            
            # Search for similar content
            result = self.supabase_client.rpc('match_documents', {
                'query_embedding': query_embedding,
                'match_threshold': 0.7,
                'match_count': limit
            }).execute()
            
            return result.data
            
        except Exception as e:
            logger.error(f"Knowledge search failed: {e}")
            return []
    
    def _generate_id(self) -> str:
        """Generate a unique ID"""
        return datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + str(abs(hash(datetime.now().isoformat())))[:6]
    
    def _save_project_locally(self, project: Dict):
        """Save project data to local JSON file"""
        try:
            # Load existing data
            all_projects = {}
            if self.local_db_path.exists():
                with open(self.local_db_path, 'r', encoding='utf-8') as f:
                    all_projects = json.load(f)
            
            # Update project
            all_projects[project['id']] = project
            
            # Save back
            with open(self.local_db_path, 'w', encoding='utf-8') as f:
                json.dump(all_projects, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save project locally: {e}")
    
    def _load_project_locally(self, project_id: str) -> Optional[Dict]:
        """Load project data from local JSON file"""
        try:
            if not self.local_db_path.exists():
                return None
                
            with open(self.local_db_path, 'r', encoding='utf-8') as f:
                all_projects = json.load(f)
                return all_projects.get(project_id)
                
        except Exception as e:
            logger.error(f"Failed to load project locally: {e}")
            return None
    
    def list_projects(self) -> List[Dict]:
        """List all tracked projects"""
        projects = []
        
        # Load from local file
        try:
            if self.local_db_path.exists():
                with open(self.local_db_path, 'r', encoding='utf-8') as f:
                    all_projects = json.load(f)
                    projects.extend(all_projects.values())
        except Exception as e:
            logger.error(f"Failed to load local projects: {e}")
        
        return projects

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Workflow Tracker with RAG")
    parser.add_argument('--start', nargs=3, metavar=('NAME', 'DESCRIPTION', 'TYPE'), 
                       help='Start a new project')
    parser.add_argument('--log', nargs=3, metavar=('PROJECT_ID', 'STEP_TYPE', 'DESCRIPTION'), 
                       help='Log a workflow step')
    parser.add_argument('--complete', nargs=2, metavar=('PROJECT_ID', 'OUTCOME'), 
                       help='Complete a project')
    parser.add_argument('--search', type=str, help='Search knowledge base')
    parser.add_argument('--list', action='store_true', help='List all projects')
    parser.add_argument('--workspace', type=str, help='Workspace root directory')
    
    args = parser.parse_args()
    
    tracker = WorkflowTracker(args.workspace)
    
    if args.start:
        name, description, project_type = args.start
        project_id = tracker.start_project(name, description, project_type)
        print(f"Started project: {project_id}")
        
    elif args.log:
        project_id, step_type, description = args.log
        success = tracker.log_step(project_id, step_type, description)
        print(f"Logged step: {'Success' if success else 'Failed'}")
        
    elif args.complete:
        project_id, outcome = args.complete
        success = tracker.complete_project(project_id, outcome)
        print(f"Completed project: {'Success' if success else 'Failed'}")
        
    elif args.search:
        results = tracker.search_knowledge(args.search)
        print(f"Found {len(results)} results:")
        for result in results:
            print(f"- {result.get('content', '')[:100]}...")
            
    elif args.list:
        projects = tracker.list_projects()
        print(f"Found {len(projects)} projects:")
        for project in projects:
            status = project.get('status', 'unknown')
            print(f"- {project['name']} ({status})")
            
    else:
        parser.print_help()

if __name__ == "__main__":
    main()