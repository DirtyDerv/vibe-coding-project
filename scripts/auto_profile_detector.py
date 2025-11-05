#!/usr/bin/env python3
"""
Auto Profile Detector - VS Code Integration
Automatically detects project type and applies profiles on workspace open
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

class AutoProfileDetector:
    def __init__(self, workspace_root: str = None):
        self.workspace_root = Path(workspace_root) if workspace_root else Path(__file__).parent.parent
        self.profiles_dir = self.workspace_root / "profiles"
        
    def detect_and_apply(self, project_path: str = None) -> bool:
        """Detect project type and automatically apply the best profile"""
        if not project_path:
            project_path = str(Path.cwd())
            
        logger.info(f"Auto-detecting profile for: {project_path}")
        
        # Detect project type
        profile_name, confidence = self.detect_project_type(project_path)
        
        logger.info(f"Detected: {profile_name} (confidence: {confidence:.2f})")
        
        # Apply profile if confidence is high enough
        if confidence >= 0.3:
            success = self.apply_profile_to_vscode(profile_name)
            if success:
                logger.info(f"Successfully applied {profile_name} profile")
                return True
            else:
                logger.error(f"Failed to apply {profile_name} profile")
                return False
        else:
            logger.info(f"Confidence too low ({confidence:.2f}), not applying profile")
            return False
    
    def detect_project_type(self, project_path: str) -> Tuple[str, float]:
        """Enhanced project type detection with confidence scoring"""
        path = Path(project_path)
        
        if not path.exists():
            return "general", 0.0
            
        scores = {}
        
        # Define detection patterns with weights
        patterns = {
            "web-dev": {
                "files": {
                    "package.json": 3.0,
                    "webpack.config.js": 2.0,
                    "vite.config.js": 2.0,
                    "next.config.js": 2.5,
                    "nuxt.config.js": 2.5,
                    "vue.config.js": 2.0,
                    "angular.json": 2.5,
                    "svelte.config.js": 2.0,
                    ".eslintrc.js": 1.0,
                    ".prettierrc": 1.0,
                    "tailwind.config.js": 1.5
                },
                "dirs": {
                    "node_modules": 2.0,
                    "src": 1.5,
                    "public": 1.5,
                    "components": 2.0,
                    "pages": 2.0,
                    "styles": 1.0,
                    "assets": 1.0
                },
                "extensions": {
                    ".jsx": 2.0,
                    ".tsx": 2.0,
                    ".vue": 2.5,
                    ".svelte": 2.5,
                    ".ts": 1.5,
                    ".js": 1.0,
                    ".css": 0.5,
                    ".scss": 1.0,
                    ".sass": 1.0
                }
            },
            "python-dev": {
                "files": {
                    "requirements.txt": 3.0,
                    "setup.py": 2.5,
                    "pyproject.toml": 2.5,
                    "Pipfile": 2.0,
                    "poetry.lock": 2.0,
                    "conda.yaml": 2.0,
                    "environment.yml": 2.0,
                    ".python-version": 1.5,
                    "manage.py": 2.5,  # Django
                    "app.py": 2.0,     # Flask
                    "main.py": 1.5
                },
                "dirs": {
                    "venv": 2.0,
                    ".venv": 2.0,
                    "__pycache__": 1.0,
                    ".pytest_cache": 1.5,
                    "tests": 1.5,
                    "src": 1.0,
                    "lib": 1.0
                },
                "extensions": {
                    ".py": 2.0,
                    ".pyx": 1.5,
                    ".pyi": 1.0,
                    ".ipynb": 1.5
                }
            },
            "data-science": {
                "files": {
                    "environment.yml": 3.0,
                    "conda.yaml": 3.0,
                    "requirements-ml.txt": 2.5,
                    "notebook.ipynb": 2.0,
                    "data_analysis.ipynb": 2.5,
                    "model.pkl": 2.0,
                    "dataset.csv": 1.5
                },
                "dirs": {
                    "notebooks": 3.0,
                    "data": 2.5,
                    "models": 2.5,
                    "experiments": 2.0,
                    "datasets": 2.0,
                    "analysis": 2.0,
                    "plots": 1.5
                },
                "extensions": {
                    ".ipynb": 3.0,
                    ".py": 1.5,
                    ".r": 2.0,
                    ".R": 2.0,
                    ".csv": 1.0,
                    ".json": 0.5,
                    ".pkl": 2.0
                }
            },
            "devops": {
                "files": {
                    "Dockerfile": 3.0,
                    "docker-compose.yml": 3.0,
                    "docker-compose.yaml": 3.0,
                    "Vagrantfile": 2.5,
                    "terraform.tf": 2.5,
                    "main.tf": 2.5,
                    "ansible.yml": 2.0,
                    "playbook.yml": 2.0,
                    ".gitlab-ci.yml": 2.0,
                    ".github/workflows": 2.0
                },
                "dirs": {
                    ".github": 2.0,
                    ".gitlab-ci": 2.0,
                    "helm": 2.5,
                    "k8s": 2.5,
                    "kubernetes": 2.5,
                    "terraform": 2.0,
                    "ansible": 2.0,
                    "docker": 1.5
                },
                "extensions": {
                    ".tf": 2.5,
                    ".yaml": 1.5,
                    ".yml": 1.5,
                    ".dockerfile": 2.0,
                    ".sh": 1.0
                }
            },
            "mobile-dev": {
                "files": {
                    "pubspec.yaml": 3.0,       # Flutter
                    "capacitor.config.ts": 2.5, # Ionic
                    "ionic.config.json": 2.5,
                    "react-native.config.js": 2.5,
                    "metro.config.js": 2.0,
                    "app.json": 1.5,          # Expo
                    "AndroidManifest.xml": 2.0
                },
                "dirs": {
                    "android": 3.0,
                    "ios": 3.0,
                    "lib": 2.0,    # Flutter
                    "platforms": 2.0,
                    "plugins": 1.5,
                    "www": 1.5
                },
                "extensions": {
                    ".dart": 3.0,
                    ".swift": 2.5,
                    ".kt": 2.0,
                    ".java": 1.5,
                    ".m": 2.0,
                    ".tsx": 1.5
                }
            },
            "rust-dev": {
                "files": {
                    "Cargo.toml": 3.0,
                    "Cargo.lock": 2.0,
                    "rust-toolchain": 1.5
                },
                "dirs": {
                    "src": 2.0,
                    "target": 1.5,
                    "tests": 1.5,
                    "benches": 1.5
                },
                "extensions": {
                    ".rs": 3.0,
                    ".toml": 1.0
                }
            },
            "go-dev": {
                "files": {
                    "go.mod": 3.0,
                    "go.sum": 2.0,
                    "main.go": 2.0,
                    "Makefile": 1.0
                },
                "dirs": {
                    "cmd": 2.0,
                    "pkg": 2.0,
                    "internal": 2.0,
                    "api": 1.5,
                    "scripts": 1.0
                },
                "extensions": {
                    ".go": 3.0
                }
            },
            "cpp-dev": {
                "files": {
                    "CMakeLists.txt": 3.0,
                    "Makefile": 2.0,
                    "meson.build": 2.0,
                    "configure.ac": 1.5,
                    "conanfile.txt": 2.0
                },
                "dirs": {
                    "src": 2.0,
                    "include": 2.0,
                    "build": 1.0,
                    "lib": 1.5,
                    "tests": 1.5
                },
                "extensions": {
                    ".cpp": 2.5,
                    ".cc": 2.5,
                    ".cxx": 2.5,
                    ".c": 2.0,
                    ".h": 2.0,
                    ".hpp": 2.0,
                    ".hxx": 2.0
                }
            }
        }
        
        # Calculate scores for each profile
        for profile_name, profile_patterns in patterns.items():
            score = 0.0
            
            # Check files
            for filename, weight in profile_patterns.get("files", {}).items():
                if (path / filename).exists():
                    score += weight
                    
            # Check directories
            for dirname, weight in profile_patterns.get("dirs", {}).items():
                dir_path = path / dirname
                if dir_path.exists() and dir_path.is_dir():
                    score += weight
                    
            # Check file extensions (sample up to 100 files for performance)
            extension_counts = {}
            file_count = 0
            for file_path in path.rglob("*"):
                if file_count > 100:  # Limit for performance
                    break
                if file_path.is_file():
                    ext = file_path.suffix.lower()
                    if ext in profile_patterns.get("extensions", {}):
                        extension_counts[ext] = extension_counts.get(ext, 0) + 1
                        file_count += 1
                        
            # Add extension scores
            for ext, count in extension_counts.items():
                if ext in profile_patterns.get("extensions", {}):
                    weight = profile_patterns["extensions"][ext]
                    # Logarithmic scaling for file counts
                    score += weight * min(count, 5)  # Cap at 5 files per extension
                    
            scores[profile_name] = score
            
        # Find best profile
        if not scores or max(scores.values()) < 1.0:
            return "general", 0.5
            
        best_profile = max(scores, key=scores.get)
        max_score = scores[best_profile]
        
        # Normalize confidence (max possible score is roughly 20)
        confidence = min(max_score / 15.0, 1.0)
        
        return best_profile, confidence
    
    def apply_profile_to_vscode(self, profile_name: str) -> bool:
        """Apply profile specifically to VS Code settings"""
        try:
            profile_file = self.profiles_dir / f"{profile_name}.json"
            if not profile_file.exists():
                logger.warning(f"Profile file not found: {profile_file}")
                return False
                
            with open(profile_file, 'r', encoding='utf-8') as f:
                profile = json.load(f)
            
            # Install extensions
            extensions = profile.get('extensions', [])
            installed_count = 0
            for extension in extensions:
                if self._install_extension(extension):
                    installed_count += 1
            
            logger.info(f"Installed {installed_count}/{len(extensions)} extensions")
            
            # Apply workspace settings
            settings = profile.get('settings', {})
            if settings:
                self._apply_workspace_settings(settings)
                logger.info("Applied workspace settings")
            
            return True
            
        except Exception as e:
            logger.error(f"Error applying profile {profile_name}: {e}")
            return False
    
    def _install_extension(self, extension_id: str) -> bool:
        """Install a VS Code extension"""
        try:
            result = subprocess.run(
                ['code', '--install-extension', extension_id],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                logger.debug(f"Extension installed/verified: {extension_id}")
                return True
            else:
                logger.debug(f"Extension install failed: {extension_id}")
                return False
        except Exception as e:
            logger.debug(f"Extension install error: {extension_id} - {e}")
            return False
    
    def _apply_workspace_settings(self, settings: Dict):
        """Apply settings to current workspace"""
        try:
            # Apply to workspace .vscode/settings.json
            vscode_dir = Path.cwd() / '.vscode'
            vscode_dir.mkdir(exist_ok=True)
            
            settings_file = vscode_dir / 'settings.json'
            
            # Read existing settings
            existing_settings = {}
            if settings_file.exists():
                try:
                    with open(settings_file, 'r', encoding='utf-8') as f:
                        existing_settings = json.load(f)
                except:
                    pass  # Ignore malformed JSON
            
            # Merge settings (new ones take precedence)
            merged_settings = {**existing_settings, **settings}
            
            # Write back
            with open(settings_file, 'w', encoding='utf-8') as f:
                json.dump(merged_settings, f, indent=4)
                
            logger.info(f"Applied settings to {settings_file}")
            
        except Exception as e:
            logger.error(f"Error applying workspace settings: {e}")

def main():
    parser = argparse.ArgumentParser(description="Auto Profile Detector for VS Code")
    parser.add_argument('--detect', type=str, help='Detect and apply profile for given path')
    parser.add_argument('--workspace', type=str, help='Workspace root directory')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    detector = AutoProfileDetector(args.workspace)
    
    if args.detect:
        success = detector.detect_and_apply(args.detect)
        sys.exit(0 if success else 1)
    else:
        # Default: detect current directory
        success = detector.detect_and_apply()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()