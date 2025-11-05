#!/usr/bin/env python3
"""
Global VS Code Profile Switcher Service
Monitors VS Code workspace changes and applies profiles automatically across all projects
"""

import json
import os
import sys
import time
import psutil
import threading
from pathlib import Path
from typing import Optional
import subprocess
import logging
import signal
from datetime import datetime

# Setup logging
log_dir = Path.home() / '.vscode'
log_dir.mkdir(exist_ok=True)
log_file = log_dir / 'global_profile_switcher.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class GlobalVSCodeMonitor:
    def __init__(self):
        self.workspace_root = Path("C:/Users/woody/OneDrive/Documents/AI/Vibe Coding")
        self.profiles_dir = self.workspace_root / "profiles"
        self.python_exe = self.workspace_root / ".venv" / "Scripts" / "python.exe"
        self.auto_detector = self.workspace_root / "scripts" / "auto_profile_detector.py"
        
        self.last_workspace = None
        self.monitoring = False
        self.check_interval = 3  # seconds
        
        logger.info("Global VS Code Monitor initialized")
        logger.info(f"Workspace root: {self.workspace_root}")
        logger.info(f"Profiles directory: {self.profiles_dir}")
        
    def get_active_vscode_workspaces(self) -> list:
        """Get all currently active VS Code workspace paths"""
        workspaces = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cwd']):
                try:
                    proc_info = proc.info
                    if not proc_info['name']:
                        continue
                        
                    # Look for VS Code processes
                    if 'code' in proc_info['name'].lower() or 'electron' in proc_info['name'].lower():
                        cmdline = proc_info['cmdline'] or []
                        
                        # Skip VS Code helper processes
                        if any(helper in ' '.join(cmdline) for helper in ['--type=', '--crashpad-handler', '--utility']):
                            continue
                            
                        # Look for workspace folder arguments
                        for i, arg in enumerate(cmdline):
                            if arg and os.path.isdir(arg) and not arg.startswith('--'):
                                workspace_path = os.path.abspath(arg)
                                if workspace_path not in workspaces:
                                    workspaces.append(workspace_path)
                                    
                        # Also check current working directory
                        try:
                            cwd = proc.cwd()
                            if cwd and os.path.isdir(cwd) and cwd not in workspaces:
                                workspaces.append(cwd)
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                            
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            logger.debug(f"Error scanning processes: {e}")
            
        return workspaces
    
    def detect_and_apply_profile(self, workspace_path: str) -> bool:
        """Detect project type and apply profile for given workspace"""
        try:
            logger.info(f"Processing workspace: {workspace_path}")
            
            # Skip if it's our own workspace (avoid recursion)
            if os.path.abspath(workspace_path) == str(self.workspace_root):
                logger.debug("Skipping own workspace")
                return True
                
            # Check if required files exist
            if not self.python_exe.exists():
                logger.error(f"Python executable not found: {self.python_exe}")
                return False
                
            if not self.auto_detector.exists():
                logger.error(f"Auto detector script not found: {self.auto_detector}")
                return False
            
            # Run the profile detector
            cmd = [
                str(self.python_exe),
                str(self.auto_detector),
                "--detect",
                workspace_path,
                "--workspace",
                str(self.workspace_root)
            ]
            
            logger.info(f"Running detection: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(self.workspace_root)
            )
            
            if result.returncode == 0:
                logger.info(f"Profile detection successful for {workspace_path}")
                logger.info(f"Output: {result.stdout.strip()}")
                if result.stderr.strip():
                    logger.debug(f"Stderr: {result.stderr.strip()}")
                return True
            else:
                logger.warning(f"Profile detection failed for {workspace_path}")
                logger.warning(f"Exit code: {result.returncode}")
                logger.warning(f"Stdout: {result.stdout.strip()}")
                logger.warning(f"Stderr: {result.stderr.strip()}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"Profile detection timed out for {workspace_path}")
            return False
        except Exception as e:
            logger.error(f"Error detecting profile for {workspace_path}: {e}")
            return False
    
    def monitor_workspaces(self):
        """Main monitoring loop"""
        logger.info("Starting global VS Code workspace monitoring...")
        logger.info(f"Check interval: {self.check_interval} seconds")
        logger.info("Press Ctrl+C to stop")
        
        self.monitoring = True
        
        try:
            while self.monitoring:
                current_workspaces = self.get_active_vscode_workspaces()
                
                # Process new workspaces
                for workspace in current_workspaces:
                    if workspace != self.last_workspace:
                        logger.info(f"New workspace detected: {workspace}")
                        
                        # Apply profile detection
                        success = self.detect_and_apply_profile(workspace)
                        
                        if success:
                            logger.info(f"Successfully processed workspace: {workspace}")
                        else:
                            logger.warning(f"Failed to process workspace: {workspace}")
                        
                        # Update last workspace
                        self.last_workspace = workspace
                        
                        # Small delay to avoid rapid switching
                        time.sleep(1)
                
                # Wait before next check
                time.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user (Ctrl+C)")
        except Exception as e:
            logger.error(f"Unexpected error in monitoring loop: {e}")
        finally:
            self.monitoring = False
            logger.info("Global VS Code monitoring stopped")
    
    def start_background_monitoring(self):
        """Start monitoring in background thread"""
        monitor_thread = threading.Thread(target=self.monitor_workspaces, daemon=True)
        monitor_thread.start()
        logger.info("Background monitoring started")
        return monitor_thread
    
    def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.monitoring = False
        logger.info("Stopping monitoring...")

def signal_handler(signum, frame):
    """Handle interrupt signals gracefully"""
    logger.info(f"Received signal {signum}, shutting down...")
    sys.exit(0)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Global VS Code Profile Switcher")
    parser.add_argument('--monitor', action='store_true', help='Start monitoring VS Code workspaces')
    parser.add_argument('--daemon', action='store_true', help='Run as background daemon')
    parser.add_argument('--test', type=str, help='Test profile detection for specific path')
    parser.add_argument('--interval', type=int, default=3, help='Check interval in seconds')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    monitor = GlobalVSCodeMonitor()
    monitor.check_interval = args.interval
    
    if args.test:
        logger.info(f"Testing profile detection for: {args.test}")
        success = monitor.detect_and_apply_profile(args.test)
        sys.exit(0 if success else 1)
        
    elif args.monitor:
        if args.daemon:
            logger.info("Starting as background daemon...")
            monitor.start_background_monitoring()
            
            # Keep main thread alive
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                monitor.stop_monitoring()
        else:
            monitor.monitor_workspaces()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()