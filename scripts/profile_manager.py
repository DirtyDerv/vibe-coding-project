#!/usr/bin/env python3
"""
AI Workspace Profile Manager
Automatically detects project types and applies appropriate VS Code profiles
"""

import json
import os
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import subprocess
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ProfileManager:
    def __init__(self, workspace_root: str = None):
        self.workspace_root = Path(workspace_root) if workspace_root else Path.cwd()
        self.profiles_dir = self.workspace_root / "profiles"
        self.current_profile = None
        
    def load_profiles(self) -> Dict:
        """Load all available profiles"""
        profiles = {}
        
        if not self.profiles_dir.exists():
            logger.warning(f"Profiles directory not found: {self.profiles_dir}")
            return profiles
            
        for profile_file in self.profiles_dir.glob("*.json"):
            try:
                with open(profile_file, 'r', encoding='utf-8') as f:
                    profile_data = json.load(f)
                    profile_name = profile_file.stem
                    profiles[profile_name] = profile_data
                    logger.debug(f"Loaded profile: {profile_name}")
            except Exception as e:
                logger.error(f"Error loading profile {profile_file}: {e}")
                
        return profiles
    
    def detect_project_type(self, project_path: str = None) -> Tuple[str, float]:
        """
        Detect project type based on files and directory structure
        Returns (profile_name, confidence_score)
        """
        if project_path is None:
            project_path = self.workspace_root
        else:
            project_path = Path(project_path)
            
        profiles = self.load_profiles()
        scores = {}
        
        # Get all files in the project
        all_files = []
        try:
            for file_path in project_path.rglob("*"):
                if file_path.is_file() and not any(part.startswith('.') for part in file_path.parts[:-1]):
                    all_files.append(file_path.name)
        except Exception as e:
            logger.error(f"Error scanning project files: {e}")
            return "general", 0.0
        
        # Calculate scores for each profile
        for profile_name, profile_data in profiles.items():
            score = 0.0
            file_patterns = profile_data.get('file_patterns', [])
            
            for pattern in file_patterns:
                if '*' in pattern:
                    # Handle wildcard patterns
                    extension = pattern.split('*')[-1] if '*' in pattern else pattern
                    matches = sum(1 for file in all_files if file.endswith(extension))
                    score += matches * 2  # Weight for matching files
                else:
                    # Exact file matches
                    if pattern in all_files:
                        score += 10  # Higher weight for specific files
                        
            # Normalize score
            if file_patterns:
                scores[profile_name] = score / len(file_patterns)
            else:
                scores[profile_name] = 0.0
                
        # Find the best match
        if scores:
            best_profile = max(scores, key=scores.get)
            confidence = min(scores[best_profile] / 10.0, 1.0)  # Cap at 1.0
            return best_profile, confidence
        else:
            return "general", 0.0
    
    def apply_profile(self, profile_name: str) -> bool:
        """Apply a specific profile to VS Code"""
        profiles = self.load_profiles()
        
        if profile_name not in profiles:
            logger.error(f"Profile '{profile_name}' not found")
            return False
            
        profile = profiles[profile_name]
        
        try:
            # Install extensions
            extensions = profile.get('extensions', [])
            for extension in extensions:
                self._install_extension(extension)
            
            # Apply settings
            settings = profile.get('settings', {})
            self._apply_settings(settings)
            
            # Setup GitHub templates if specified
            github_templates = profile.get('github_templates', {})
            if github_templates:
                self._setup_github_templates(github_templates)
            
            self.current_profile = profile_name
            logger.info(f"Successfully applied profile: {profile_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error applying profile {profile_name}: {e}")
            return False
    
    def _install_extension(self, extension_id: str):
        """Install a VS Code extension"""
        try:
            result = subprocess.run(
                ['code', '--install-extension', extension_id],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                logger.info(f"Installed extension: {extension_id}")
            else:
                logger.warning(f"Failed to install extension {extension_id}: {result.stderr}")
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout installing extension: {extension_id}")
        except Exception as e:
            logger.error(f"Error installing extension {extension_id}: {e}")
    
    def _apply_settings(self, settings: Dict):
        """Apply VS Code settings"""
        vscode_dir = self.workspace_root / ".vscode"
        settings_file = vscode_dir / "settings.json"
        
        # Create .vscode directory if it doesn't exist
        vscode_dir.mkdir(exist_ok=True)
        
        # Load existing settings
        existing_settings = {}
        if settings_file.exists():
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    existing_settings = json.load(f)
            except Exception as e:
                logger.warning(f"Error reading existing settings: {e}")
        
        # Merge settings
        existing_settings.update(settings)
        
        # Write updated settings
        try:
            with open(settings_file, 'w', encoding='utf-8') as f:
                json.dump(existing_settings, f, indent=2)
            logger.info("Applied VS Code settings")
        except Exception as e:
            logger.error(f"Error writing settings: {e}")
    
    def _setup_github_templates(self, templates: Dict):
        """Setup GitHub issue and PR templates"""
        github_dir = self.workspace_root / ".github"
        
        # Setup workflows
        if 'workflows' in templates:
            workflows_dir = github_dir / "workflows"
            workflows_dir.mkdir(parents=True, exist_ok=True)
            
            for workflow in templates['workflows']:
                workflow_file = workflows_dir / workflow['name']
                try:
                    with open(workflow_file, 'w', encoding='utf-8') as f:
                        f.write(workflow['content'])
                    logger.info(f"Created workflow: {workflow['name']}")
                except Exception as e:
                    logger.error(f"Error creating workflow {workflow['name']}: {e}")
        
        # Setup issue templates
        if 'issue_templates' in templates:
            templates_dir = github_dir / "ISSUE_TEMPLATE"
            templates_dir.mkdir(parents=True, exist_ok=True)
            
            for template in templates['issue_templates']:
                template_file = templates_dir / template['name']
                try:
                    with open(template_file, 'w', encoding='utf-8') as f:
                        f.write(template['content'])
                    logger.info(f"Created issue template: {template['name']}")
                except Exception as e:
                    logger.error(f"Error creating issue template {template['name']}: {e}")
    
    def auto_switch(self) -> bool:
        """Automatically detect and switch to the best profile"""
        profile_name, confidence = self.detect_project_type()
        
        if confidence > 0.5:  # Only switch if we're confident
            logger.info(f"Auto-detected project type: {profile_name} (confidence: {confidence:.2f})")
            return self.apply_profile(profile_name)
        else:
            logger.info(f"Low confidence in detection ({confidence:.2f}). Using general profile.")
            return self.apply_profile("general") if "general" in self.load_profiles() else False
    
    def list_profiles(self):
        """List all available profiles"""
        profiles = self.load_profiles()
        
        print("Available Profiles:")
        print("-" * 50)
        for name, profile in profiles.items():
            description = profile.get('description', 'No description')
            print(f"• {name}: {description}")
        
        if self.current_profile:
            print(f"\nCurrent Profile: {self.current_profile}")

def main():
    parser = argparse.ArgumentParser(description="AI Workspace Profile Manager")
    parser.add_argument('--detect', action='store_true', help='Detect project type')
    parser.add_argument('--apply', type=str, help='Apply specific profile')
    parser.add_argument('--auto', action='store_true', help='Auto-detect and apply profile')
    parser.add_argument('--list', action='store_true', help='List available profiles')
    parser.add_argument('--workspace', type=str, help='Workspace root directory')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    manager = ProfileManager(args.workspace)
    
    if args.detect:
        profile_name, confidence = manager.detect_project_type()
        print(f"Detected project type: {profile_name}")
        print(f"Confidence: {confidence:.2f}")
        
    elif args.apply:
        success = manager.apply_profile(args.apply)
        sys.exit(0 if success else 1)
        
    elif args.auto:
        success = manager.auto_switch()
        sys.exit(0 if success else 1)
        
    elif args.list:
        manager.list_profiles()
        
    else:
        parser.print_help()

if __name__ == "__main__":
    main()