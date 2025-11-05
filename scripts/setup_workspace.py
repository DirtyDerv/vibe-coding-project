#!/usr/bin/env python3
"""
AI Workspace Setup Script
Sets up the complete multi-profile workspace with all necessary components
"""

import os
import sys
import json
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WorkspaceSetup:
    def __init__(self, workspace_root: str = None):
        self.workspace_root = Path(workspace_root) if workspace_root else Path.cwd()
        self.required_dirs = [
            "profiles", "scripts", "database", "docker", 
            "docs/projects", "data", ".vscode", ".github/workflows", ".github/ISSUE_TEMPLATE"
        ]
        
    def setup_workspace(self):
        """Complete workspace setup"""
        logger.info("Setting up AI Workspace...")
        
        # Create directory structure
        self._create_directories()
        
        # Setup environment file
        self._setup_environment()
        
        # Install Python requirements
        self._setup_python_environment()
        
        # Setup VS Code workspace
        self._setup_vscode_workspace()
        
        # Initialize git if not already done
        self._setup_git()
        
        logger.info("✅ Workspace setup complete!")
        self._print_next_steps()
    
    def _create_directories(self):
        """Create required directory structure"""
        logger.info("Creating directory structure...")
        
        for dir_path in self.required_dirs:
            full_path = self.workspace_root / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Created directory: {dir_path}")
    
    def _setup_environment(self):
        """Setup environment variables"""
        env_file = self.workspace_root / ".env"
        docker_env = self.workspace_root / "docker" / ".env"
        
        if not env_file.exists():
            # Copy from docker example
            docker_example = self.workspace_root / "docker" / ".env.example"
            if docker_example.exists():
                shutil.copy2(docker_example, env_file)
                logger.info("Created .env file from docker example")
            
            # Also copy to docker directory for compose
            if docker_example.exists() and not docker_env.exists():
                shutil.copy2(docker_example, docker_env)
                logger.info("Created docker/.env file")
    
    def _setup_python_environment(self):
        """Setup Python virtual environment and install requirements"""
        venv_path = self.workspace_root / "venv"
        requirements_file = self.workspace_root / "requirements.txt"
        
        # Create requirements.txt if it doesn't exist
        if not requirements_file.exists():
            requirements = [
                "supabase==2.7.4",
                "google-generativeai==0.7.2",
                "anthropic==0.34.1",
                "python-dotenv==1.0.1",
                "requests==2.31.0",
                "pydantic==2.5.0",
                "numpy==1.24.4",
                "pandas==2.1.4"
            ]
            
            with open(requirements_file, 'w') as f:
                f.write('\\n'.join(requirements))
            logger.info("Created requirements.txt")
        
        # Create virtual environment if it doesn't exist
        if not venv_path.exists():
            try:
                subprocess.run([sys.executable, "-m", "venv", str(venv_path)], check=True)
                logger.info("Created Python virtual environment")
                
                # Install requirements
                pip_path = venv_path / "Scripts" / "pip.exe" if os.name == "nt" else venv_path / "bin" / "pip"
                if pip_path.exists():
                    subprocess.run([str(pip_path), "install", "-r", str(requirements_file)], check=True)
                    logger.info("Installed Python requirements")
                    
            except subprocess.CalledProcessError as e:
                logger.warning(f"Failed to setup Python environment: {e}")
    
    def _setup_vscode_workspace(self):
        """Setup VS Code workspace configuration"""
        workspace_file = self.workspace_root / "multi-profile-workspace.code-workspace"
        
        if workspace_file.exists():
            logger.info("VS Code workspace file already exists")
        else:
            logger.warning("VS Code workspace file not found - should have been created earlier")
    
    def _setup_git(self):
        """Initialize git repository if needed"""
        git_dir = self.workspace_root / ".git"
        
        if not git_dir.exists():
            try:
                subprocess.run(["git", "init"], cwd=self.workspace_root, check=True)
                logger.info("Initialized git repository")
                
                # Create .gitignore
                gitignore_content = """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
.env
.venv

# VS Code
.vscode/settings.json

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Database
*.db
*.sqlite3

# Docker
docker/.env

# Data
data/
*.csv
*.json
!profiles/*.json
!**/package.json

# Documentation
docs/generated/
"""
                gitignore_path = self.workspace_root / ".gitignore"
                with open(gitignore_path, 'w') as f:
                    f.write(gitignore_content.strip())
                logger.info("Created .gitignore file")
                
            except subprocess.CalledProcessError:
                logger.warning("Git not available or failed to initialize")
    
    def _print_next_steps(self):
        """Print next steps for the user"""
        print("\\n" + "="*60)
        print("🎉 AI WORKSPACE SETUP COMPLETE!")
        print("="*60)
        print("\\n📋 NEXT STEPS:")
        print("\\n1. 🐳 Start Supabase with Docker:")
        print("   cd docker")
        print("   docker-compose up -d")
        print("\\n2. 🌐 Access Supabase Studio:")
        print("   http://localhost:3001")
        print("\\n3. 🔧 Configure your .env file:")
        print("   - Add your Google Gemini API key (GOOGLE_API_KEY)")
        print("   - Add your Anthropic Claude API key (ANTHROPIC_API_KEY)")
        print("   - Choose your default AI provider (DEFAULT_AI_PROVIDER)")
        print("   - Update Supabase credentials if needed")
        print("\\n4. 🚀 Open VS Code workspace:")
        print("   code multi-profile-workspace.code-workspace")
        print("\\n5. 🔍 Test profile detection:")
        print("   python scripts/profile_manager.py --detect")
        print("\\n6. 📝 Start a new project:")
        print("   python scripts/workflow_tracker.py --start 'My Project' 'Description' 'web'")
        print("\\n💡 Available VS Code tasks:")
        print("   - Start Docker Supabase")
        print("   - Stop Docker Supabase") 
        print("   - Setup AI Workspace")
        print("   - Detect Project Type")
        print("\\n🔗 Key URLs:")
        print("   - Supabase Studio: http://localhost:3001")
        print("   - Supabase API: http://localhost:8000")
        print("   - Supabase DB: localhost:5432")
        print("\\n" + "="*60)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Setup AI Workspace")
    parser.add_argument('--workspace', type=str, help='Workspace root directory')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    setup = WorkspaceSetup(args.workspace)
    setup.setup_workspace()

if __name__ == "__main__":
    main()