# VS Code Global Profile Switcher
# Automatically switches profiles based on project detection across any workspace

param(
    [string]$Action = "start",
    [switch]$Background = $false,
    [switch]$Verbose = $false
)

$WorkspaceRoot = "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding"
$PythonExe = "$WorkspaceRoot\.venv\Scripts\python.exe"
$SwitcherScript = "$WorkspaceRoot\scripts\global_profile_switcher.py"
$LogFile = "$env:USERPROFILE\.vscode\profile_switcher.log"

function Write-Status {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] [$Level] $Message"
    Write-Host $logMessage
    if (Test-Path (Split-Path $LogFile)) {
        Add-Content -Path $LogFile -Value $logMessage
    }
}

function Install-Dependencies {
    Write-Status "Installing required dependencies..."
    try {
        & $PythonExe -m pip install psutil --quiet
        Write-Status "Dependencies installed successfully"
        return $true
    }
    catch {
        Write-Status "Failed to install dependencies: $($_.Exception.Message)" "ERROR"
        return $false
    }
}

function Start-ProfileSwitcher {
    Write-Status "Starting VS Code Global Profile Switcher..."
    
    # Ensure dependencies are installed
    if (-not (Install-Dependencies)) {
        Write-Status "Cannot start due to dependency issues" "ERROR"
        return
    }
    
    Write-Status "Profile switcher will monitor workspace changes and auto-apply profiles"
    Write-Status "Log file: $LogFile"
    Write-Status "Press Ctrl+C to stop monitoring"
    Write-Status ""
    
    try {
        if ($Background) {
            # Start in background
            $job = Start-Job -ScriptBlock {
                param($PythonExe, $SwitcherScript)
                & $PythonExe $SwitcherScript --monitor
            } -ArgumentList $PythonExe, $SwitcherScript
            
            Write-Status "Profile switcher started in background (Job ID: $($job.Id))"
            Write-Status "Use 'Stop-ProfileSwitcher' or 'Get-Job | Remove-Job' to stop"
            return $job
        }
        else {
            # Start in foreground
            & $PythonExe $SwitcherScript --monitor
        }
    }
    catch {
        Write-Status "Error starting profile switcher: $($_.Exception.Message)" "ERROR"
    }
}

function Stop-ProfileSwitcher {
    Write-Status "Stopping profile switcher background jobs..."
    $jobs = Get-Job | Where-Object { $_.Command -like "*global_profile_switcher*" }
    
    if ($jobs) {
        $jobs | Stop-Job
        $jobs | Remove-Job
        Write-Status "Stopped $($jobs.Count) profile switcher job(s)"
    }
    else {
        Write-Status "No running profile switcher jobs found"
    }
}

function Test-ProjectDetection {
    param([string]$ProjectPath = $PWD)
    
    Write-Status "Testing project detection for: $ProjectPath"
    
    try {
        $result = & $PythonExe $SwitcherScript --detect $ProjectPath
        Write-Status "Detection result: $result"
    }
    catch {
        Write-Status "Error testing detection: $($_.Exception.Message)" "ERROR"
    }
}

function Show-Usage {
    Write-Host @"
VS Code Global Profile Switcher

USAGE:
    .\start_profile_switcher.ps1 [OPTIONS]

OPTIONS:
    -Action <action>     Action to perform: start, stop, test, status
    -Background          Run profile switcher in background
    -Verbose             Enable verbose logging

EXAMPLES:
    .\start_profile_switcher.ps1                    # Start in foreground
    .\start_profile_switcher.ps1 -Background        # Start in background
    .\start_profile_switcher.ps1 -Action stop       # Stop background jobs
    .\start_profile_switcher.ps1 -Action test       # Test project detection
    .\start_profile_switcher.ps1 -Action status     # Show status

FEATURES:
    • Automatically detects project types (React, Python, Rust, Go, etc.)
    • Applies appropriate VS Code profiles globally
    • Works across any workspace you open in VS Code
    • Learns from your workflow patterns
    • Tracks profile switches in RAG database

The profile switcher will monitor VS Code and automatically apply the best
profile when you open different types of projects.
"@
}

function Show-Status {
    Write-Status "VS Code Global Profile Switcher Status"
    Write-Status "======================================"
    
    # Check if Python environment exists
    if (Test-Path $PythonExe) {
        Write-Status "✅ Python environment: Ready"
    } else {
        Write-Status "❌ Python environment: Not found"
    }
    
    # Check if switcher script exists
    if (Test-Path $SwitcherScript) {
        Write-Status "✅ Switcher script: Ready"
    } else {
        Write-Status "❌ Switcher script: Not found"
    }
    
    # Check running jobs
    $jobs = Get-Job | Where-Object { $_.Command -like "*global_profile_switcher*" }
    if ($jobs) {
        Write-Status "✅ Background jobs: $($jobs.Count) running"
        $jobs | ForEach-Object { Write-Status "   Job $($_.Id): $($_.State)" }
    } else {
        Write-Status "⚠️  Background jobs: None running"
    }
    
    # Check log file
    if (Test-Path $LogFile) {
        $logSize = (Get-Item $LogFile).Length
        Write-Status "✅ Log file: $LogFile ($([math]::Round($logSize/1KB, 2)) KB)"
    } else {
        Write-Status "⚠️  Log file: Not created yet"
    }
    
    # Check profiles directory
    $profilesDir = "$WorkspaceRoot\profiles"
    if (Test-Path $profilesDir) {
        $profileCount = (Get-ChildItem "$profilesDir\*.json").Count
        Write-Status "✅ Profiles: $profileCount available"
    } else {
        Write-Status "❌ Profiles: Directory not found"
    }
}

# Main execution
switch ($Action.ToLower()) {
    "start" {
        Start-ProfileSwitcher
    }
    "stop" {
        Stop-ProfileSwitcher
    }
    "test" {
        Test-ProjectDetection
    }
    "status" {
        Show-Status
    }
    default {
        Show-Usage
    }
}