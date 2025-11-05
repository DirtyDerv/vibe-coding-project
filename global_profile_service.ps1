# Global VS Code Profile Switcher Service
# Monitors ALL VS Code workspaces and applies profiles automatically

param(
    [string]$Action = "start",
    [switch]$Install = $false,
    [switch]$Uninstall = $false,
    [int]$CheckInterval = 3
)

$WorkspaceRoot = "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding"
$PythonExe = "$WorkspaceRoot\.venv\Scripts\python.exe"
$MonitorScript = "$WorkspaceRoot\scripts\global_vscode_monitor.py"
$ServiceName = "VSCodeProfileSwitcher"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] [$Level] $Message"
}

function Test-Dependencies {
    if (-not (Test-Path $PythonExe)) {
        Write-Log "Python executable not found: $PythonExe" "ERROR"
        return $false
    }
    
    if (-not (Test-Path $MonitorScript)) {
        Write-Log "Monitor script not found: $MonitorScript" "ERROR"
        return $false
    }
    
    # Test if psutil is installed
    try {
        $result = & $PythonExe -c "import psutil; print('OK')" 2>&1
        if ($result -like "*OK*") {
            Write-Log "Dependencies verified: OK"
            return $true
        } else {
            Write-Log "Installing psutil..." "WARN"
            & $PythonExe -m pip install psutil --quiet
            return $true
        }
    }
    catch {
        Write-Log "Failed to verify/install dependencies: $($_.Exception.Message)" "ERROR"
        return $false
    }
}

function Start-GlobalMonitor {
    Write-Log "Starting Global VS Code Profile Switcher..."
    
    if (-not (Test-Dependencies)) {
        Write-Log "Cannot start due to missing dependencies" "ERROR"
        return
    }
    
    # Check if already running
    $existing = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandLine -like "*global_vscode_monitor*"
    }
    
    if ($existing) {
        Write-Log "Global monitor is already running (PID: $($existing.Id))" "WARN"
        return
    }
    
    Write-Log "Monitor will automatically detect VS Code workspace changes"
    Write-Log "and apply appropriate profiles across ALL projects"
    Write-Log "Check interval: $CheckInterval seconds"
    Write-Log "Log file: $env:USERPROFILE\.vscode\global_profile_switcher.log"
    Write-Log ""
    
    try {
        # Start the monitor
        $process = Start-Process -FilePath $PythonExe -ArgumentList @(
            $MonitorScript,
            "--monitor",
            "--interval", $CheckInterval,
            "--verbose"
        ) -WindowStyle Hidden -PassThru
        
        Write-Log "Global VS Code Profile Switcher started successfully!"
        Write-Log "Process ID: $($process.Id)"
        Write-Log "The monitor is now running in the background"
        Write-Log ""
        Write-Log "🎯 What happens now:"
        Write-Log "  • Every time you open a folder in VS Code"
        Write-Log "  • The system will automatically detect the project type"
        Write-Log "  • And apply the perfect profile configuration"
        Write-Log "  • This works for ANY project, anywhere on your system!"
        Write-Log ""
        Write-Log "Use 'Stop-GlobalMonitor' to stop the service"
        
        return $process
        
    }
    catch {
        Write-Log "Failed to start global monitor: $($_.Exception.Message)" "ERROR"
    }
}

function Stop-GlobalMonitor {
    Write-Log "Stopping Global VS Code Profile Switcher..."
    
    $processes = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
        try {
            $_.CommandLine -like "*global_vscode_monitor*"
        } catch {
            $false
        }
    }
    
    if ($processes) {
        $processes | ForEach-Object {
            Write-Log "Stopping process PID: $($_.Id)"
            Stop-Process -Id $_.Id -Force
        }
        Write-Log "Global monitor stopped"
    } else {
        Write-Log "No running global monitor processes found"
    }
}

function Show-Status {
    Write-Log "Global VS Code Profile Switcher Status"
    Write-Log "====================================="
    
    # Check dependencies
    if (Test-Path $PythonExe) {
        Write-Log "✅ Python environment: Ready"
    } else {
        Write-Log "❌ Python environment: Not found"
    }
    
    if (Test-Path $MonitorScript) {
        Write-Log "✅ Monitor script: Ready"
    } else {
        Write-Log "❌ Monitor script: Not found"
    }
    
    # Check if running
    $processes = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
        try {
            $_.CommandLine -like "*global_vscode_monitor*"
        } catch {
            $false
        }
    }
    
    if ($processes) {
        Write-Log "✅ Service status: Running"
        $processes | ForEach-Object {
            Write-Log "   Process ID: $($_.Id)"
            Write-Log "   Started: $($_.StartTime)"
        }
    } else {
        Write-Log "⚠️  Service status: Not running"
    }
    
    # Check log file
    $logFile = "$env:USERPROFILE\.vscode\global_profile_switcher.log"
    if (Test-Path $logFile) {
        $logSize = (Get-Item $logFile).Length
        Write-Log "✅ Log file: $logFile ($([math]::Round($logSize/1KB, 2)) KB)"
        
        Write-Log ""
        Write-Log "Recent log entries:"
        Get-Content $logFile -Tail 5 | ForEach-Object {
            Write-Log "   $_"
        }
    } else {
        Write-Log "⚠️  Log file: Not created yet"
    }
}

function Test-Detection {
    param([string]$ProjectPath = $PWD)
    
    Write-Log "Testing profile detection for: $ProjectPath"
    
    if (-not (Test-Dependencies)) {
        return
    }
    
    try {
        $result = & $PythonExe $MonitorScript --test $ProjectPath
        Write-Log "Test completed successfully"
        Write-Log "Output: $result"
    }
    catch {
        Write-Log "Test failed: $($_.Exception.Message)" "ERROR"
    }
}

function Install-StartupTask {
    Write-Log "Installing Windows startup task..."
    
    $taskName = "VSCodeProfileSwitcher"
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Action start"
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    
    try {
        Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description "Global VS Code Profile Switcher" -Force
        Write-Log "Startup task installed successfully"
        Write-Log "The service will now start automatically when you log in"
    }
    catch {
        Write-Log "Failed to install startup task: $($_.Exception.Message)" "ERROR"
    }
}

function Uninstall-StartupTask {
    Write-Log "Removing Windows startup task..."
    
    try {
        Unregister-ScheduledTask -TaskName "VSCodeProfileSwitcher" -Confirm:$false
        Write-Log "Startup task removed successfully"
    }
    catch {
        Write-Log "Failed to remove startup task: $($_.Exception.Message)" "ERROR"
    }
}

function Show-Help {
    Write-Host @"
Global VS Code Profile Switcher Service

USAGE:
    .\global_profile_service.ps1 [OPTIONS]

OPTIONS:
    -Action <action>     Action: start, stop, status, test
    -Install             Install as Windows startup task
    -Uninstall           Remove Windows startup task
    -CheckInterval <n>   Check interval in seconds (default: 3)

EXAMPLES:
    .\global_profile_service.ps1 -Action start     # Start monitoring
    .\global_profile_service.ps1 -Action stop      # Stop monitoring  
    .\global_profile_service.ps1 -Action status    # Show status
    .\global_profile_service.ps1 -Action test      # Test current folder
    .\global_profile_service.ps1 -Install          # Install startup task

DESCRIPTION:
    This service monitors ALL VS Code instances and automatically applies
    the appropriate profile when you open any project folder.
    
    Once started, it works globally across your entire system!
"@
}

# Main execution
switch ($Action.ToLower()) {
    "start" {
        if ($Install) {
            Install-StartupTask
        }
        Start-GlobalMonitor
    }
    "stop" {
        Stop-GlobalMonitor
    }
    "status" {
        Show-Status
    }
    "test" {
        Test-Detection
    }
    default {
        Show-Help
    }
}

if ($Uninstall) {
    Uninstall-StartupTask
}