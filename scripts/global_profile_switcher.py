"""
Global Profile Switcher - VS Code Extension Integration
Automatically switches profiles when opening any folder/workspace in VS Code
"""

import json
import os
import sys
import time
import psutil
from pathlib import Path
from typing import Dict, Optional
import subprocess
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Path.home() / '.vscode' / 'profile_switcher.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class GlobalProfileSwitcher:
    def __init__(self):
        self.vscode_settings_path = Path.home() / 'AppData' / 'Roaming' / 'Code' / 'User'
        self.workspace_root = Path(__file__).parent.parent
        self.profiles_dir = self.workspace_root / "profiles"
        self.last_workspace = None
        self.monitoring = False
        
    def get_active_vscode_workspace(self) -> Optional[str]:
        """Get the currently active VS Code workspace path"""
        try:
            # Try to get workspace from VS Code process command line
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] and 'code' in proc.info['name'].lower():
                        cmdline = proc.info['cmdline'] or []
                        for i, arg in enumerate(cmdline):
                            if arg and os.path.isdir(arg) and not arg.startswith('--'):
                                return os.path.abspath(arg)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
            # Fallback: check recent workspace from VS Code settings
            return self._get_recent_workspace()
            
        except Exception as e:
            logger.error(f"Error getting active workspace: {e}")
            return None
    
    def _get_recent_workspace(self) -> Optional[str]:
        """Get the most recent workspace from VS Code storage"""
        try:
            storage_path = self.vscode_settings_path / 'globalStorage' / 'storage.json'
            if storage_path.exists():
                with open(storage_path, 'r', encoding='utf-8') as f:
                    storage = json.load(f)
                    
                # Look for recent workspaces
                recent_workspaces = storage.get('workbench.panel.repl.history', [])
                if recent_workspaces:
                    return recent_workspaces[0]
                    
        except Exception as e:
            logger.debug(f"Could not read VS Code storage: {e}")
            
        return None
    
    def detect_project_type(self, project_path: str) -> tuple[str, float]:
        """Detect project type based on files and directory structure"""
        if not os.path.exists(project_path):
            return "general", 0.0
            
        path = Path(project_path)
        scores = {}
        
        # Check for specific files and patterns
        detection_patterns = {
            "web-dev": {
                "files": ["package.json", "webpack.config.js", "vite.config.js", "next.config.js"],
                "dirs": ["node_modules", "src", "public"],
                "extensions": [".jsx", ".tsx", ".vue", ".svelte"]
            },
            "python-dev": {
                "files": ["requirements.txt", "setup.py", "pyproject.toml", "Pipfile", ".python-version"],
                "dirs": ["venv", ".venv", "__pycache__"],
                "extensions": [".py", ".pyx", ".pyi"]
            },
            "data-science": {
                "files": ["environment.yml", "conda.yaml", "notebook.ipynb"],
                "dirs": ["notebooks", "data", "models"],
                "extensions": [".ipynb", ".py", ".r", ".R"]
            },
            "devops": {
                "files": ["Dockerfile", "docker-compose.yml", "Vagrantfile", "terraform.tf"],
                "dirs": [".github", ".gitlab-ci", "helm", "k8s", "kubernetes"],
                "extensions": [".tf", ".yaml", ".yml"]
            },
            "mobile-dev": {
                "files": ["pubspec.yaml", "android", "ios", "capacitor.config.ts"],
                "dirs": ["android", "ios", "lib", "platforms"],
                "extensions": [".dart", ".swift", ".kt"]
            },
            "rust-dev": {
                "files": ["Cargo.toml", "Cargo.lock"],
                "dirs": ["src", "target"],
                "extensions": [".rs"]
            },
            "go-dev": {
                "files": ["go.mod", "go.sum", "main.go"],
                "dirs": ["cmd", "pkg", "internal"],
                "extensions": [".go"]
            },
            "cpp-dev": {
                "files": ["CMakeLists.txt", "Makefile", "meson.build"],
                "dirs": ["src", "include", "build"],
                "extensions": [".cpp", ".c", ".h", ".hpp", ".cc"]
            }
        }
        
        for profile_name, patterns in detection_patterns.items():
            score = 0.0
            
            # Check for specific files
            for file in patterns["files"]:
                if (path / file).exists():
                    score += 2.0
                    
            # Check for directories
            for dir_name in patterns["dirs"]:
                if (path / dir_name).exists() and (path / dir_name).is_dir():
                    score += 1.5
                    
            # Check for file extensions
            extensions_found = set()
            for file_path in path.rglob("*"):
                if file_path.is_file() and file_path.suffix in patterns["extensions"]:
                    extensions_found.add(file_path.suffix)
                    
            score += len(extensions_found) * 1.0
            
            scores[profile_name] = score
            
        if not scores or max(scores.values()) < 1.0:
            return "general", 0.5
            
        best_profile = max(scores, key=scores.get)
        confidence = min(scores[best_profile] / 10.0, 1.0)  # Normalize to 0-1
        
        return best_profile, confidence
    
    def apply_profile_globally(self, profile_name: str) -> bool:
        """Apply a profile to VS Code globally"""
        try:
            profile_file = self.profiles_dir / f"{profile_name}.json"
            if not profile_file.exists():
                logger.warning(f"Profile file not found: {profile_file}")
                return False
                
            with open(profile_file, 'r', encoding='utf-8') as f:
                profile = json.load(f)
            
            # Apply extensions globally
            extensions = profile.get('extensions', [])
            for extension in extensions:
                self._install_extension(extension)
            
            # Apply global settings
            settings = profile.get('settings', {})
            self._apply_global_settings(settings)
            
            logger.info(f"Successfully applied global profile: {profile_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error applying global profile {profile_name}: {e}")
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
                logger.debug(f"Extension already installed or failed: {extension_id}")
        except Exception as e:
            logger.debug(f"Extension installation skipped: {extension_id} - {e}")
    
    def _apply_global_settings(self, settings: Dict):
        """Apply settings to VS Code global settings.json"""
        try:
            settings_file = self.vscode_settings_path / 'settings.json'
            
            # Read existing settings
            existing_settings = {}
            if settings_file.exists():
                with open(settings_file, 'r', encoding='utf-8') as f:
                    existing_settings = json.load(f)
            
            # Merge with new settings (new settings take precedence)
            merged_settings = {**existing_settings, **settings}
            
            # Write back to settings.json
            os.makedirs(settings_file.parent, exist_ok=True)
            with open(settings_file, 'w', encoding='utf-8') as f:
                json.dump(merged_settings, f, indent=4)
                
            logger.info("Applied global settings")
            
        except Exception as e:
            logger.error(f"Error applying global settings: {e}")
    
    def monitor_workspace_changes(self):
        """Monitor for workspace changes and auto-switch profiles"""
        logger.info("Starting global profile monitor...")
        self.monitoring = True
        
        try:
            while self.monitoring:
                current_workspace = self.get_active_vscode_workspace()
                
                if current_workspace and current_workspace != self.last_workspace:
                    logger.info(f"Detected workspace change: {current_workspace}")
                    
                    # Detect and apply appropriate profile
                    profile_name, confidence = self.detect_project_type(current_workspace)
                    
                    if confidence > 0.3:  # Only apply if we're reasonably confident
                        logger.info(f"Auto-switching to profile: {profile_name} (confidence: {confidence:.2f})")
                        self.apply_profile_globally(profile_name)
                        
                        # Track workspace switch
                        self._track_workspace_switch(current_workspace, profile_name, confidence)
                    
                    self.last_workspace = current_workspace
                
                time.sleep(5)  # Check every 5 seconds
                
        except KeyboardInterrupt:
            logger.info("Profile monitor stopped by user")
        except Exception as e:
            logger.error(f"Error in profile monitor: {e}")
        finally:
            self.monitoring = False
    
    def _track_workspace_switch(self, workspace_path: str, profile_name: str, confidence: float):
        """Track workspace switches for learning and analytics"""
        try:
            from scripts.workflow_tracker import WorkflowTracker
            tracker = WorkflowTracker()
            
            tracker.track_step(
                project_name=f"Profile Switch - {Path(workspace_path).name}",
                step_type="profile_switch",
                description=f"Auto-switched to {profile_name} profile for workspace: {workspace_path}",
                outcome=f"Applied {profile_name} profile with {confidence:.2f} confidence",
                metadata={
                    "workspace_path": workspace_path,
                    "profile_name": profile_name,
                    "confidence": confidence,
                    "timestamp": datetime.now().isoformat()
                }
            )
        except Exception as e:
            logger.debug(f"Could not track workspace switch: {e}")
    
    def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.monitoring = False

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Global Profile Switcher")
    parser.add_argument('--monitor', action='store_true', help='Start monitoring for workspace changes')
    parser.add_argument('--detect', type=str, help='Detect project type for given path')
    parser.add_argument('--apply', type=str, help='Apply specific profile globally')
    parser.add_argument('--stop', action='store_true', help='Stop monitoring service')
    
    args = parser.parse_args()
    
    switcher = GlobalProfileSwitcher()
    
    if args.monitor:
        switcher.monitor_workspace_changes()
    elif args.detect:
        profile, confidence = switcher.detect_project_type(args.detect)
        print(f"Detected: {profile} (confidence: {confidence:.2f})")
    elif args.apply:
        success = switcher.apply_profile_globally(args.apply)
        sys.exit(0 if success else 1)
    elif args.stop:
        # Signal to stop monitoring (would need process management)
        print("Use Ctrl+C to stop the monitor")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()