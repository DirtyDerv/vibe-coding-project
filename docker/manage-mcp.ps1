# Supabase MCP Server Management Script (PowerShell)

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("build", "start", "stop", "restart", "status", "logs", "config")]
    [string]$Action
)

$DockerDir = "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding\docker"
$ComposeFile = "$DockerDir\docker-compose.yml"
$EnvFile = "$DockerDir\.env"

function Write-Status {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Test-Docker {
    try {
        $null = Get-Command docker -ErrorAction Stop
        $null = Get-Command docker-compose -ErrorAction Stop
        return $true
    }
    catch {
        Write-Error "Docker or Docker Compose is not installed or not in PATH"
        return $false
    }
}

function Build-McpServer {
    Write-Status "Building Supabase MCP Server container..."
    Set-Location $DockerDir
    
    $result = docker-compose build mcp-server
    
    if ($LASTEXITCODE -eq 0) {
        Write-Success "MCP Server container built successfully"
    }
    else {
        Write-Error "Failed to build MCP Server container"
        exit 1
    }
}

function Start-McpServer {
    Write-Status "Starting Supabase MCP Server..."
    Set-Location $DockerDir
    
    # Start just the MCP server and its dependencies
    $result = docker-compose up -d mcp-server
    
    if ($LASTEXITCODE -eq 0) {
        Write-Success "MCP Server started successfully"
        Write-Status "MCP Server is available at: http://localhost:3002"
        Write-Status "Health check: http://localhost:3002/health"
        Write-Status "Configuration: http://localhost:3002/config"
    }
    else {
        Write-Error "Failed to start MCP Server"
        exit 1
    }
}

function Stop-McpServer {
    Write-Status "Stopping Supabase MCP Server..."
    Set-Location $DockerDir
    
    $result = docker-compose stop mcp-server
    
    if ($LASTEXITCODE -eq 0) {
        Write-Success "MCP Server stopped successfully"
    }
    else {
        Write-Error "Failed to stop MCP Server"
        exit 1
    }
}

function Restart-McpServer {
    Write-Status "Restarting Supabase MCP Server..."
    Stop-McpServer
    Start-McpServer
}

function Test-McpStatus {
    Write-Status "Checking MCP Server status..."
    Set-Location $DockerDir
    
    # Check if container is running
    $containerStatus = docker-compose ps mcp-server
    
    if ($containerStatus -match "Up") {
        Write-Success "MCP Server is running"
        
        # Test health endpoint
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:3002/health" -TimeoutSec 5 -ErrorAction Stop
            Write-Success "MCP Server health check passed"
        }
        catch {
            Write-Warning "MCP Server is running but health check failed"
        }
    }
    else {
        Write-Error "MCP Server is not running"
    }
}

function Show-Logs {
    Write-Status "Showing MCP Server logs..."
    Set-Location $DockerDir
    
    docker-compose logs -f mcp-server
}

function Show-Config {
    Write-Status "MCP Server Configuration:"
    Write-Host ""
    Write-Host "Endpoints:"
    Write-Host "  Health: http://localhost:3002/health"
    Write-Host "  Info: http://localhost:3002/info"
    Write-Host "  Config: http://localhost:3002/config"
    Write-Host "  MCP: http://localhost:3002/mcp"
    Write-Host ""
    Write-Host "To test the server:"
    Write-Host "  Invoke-WebRequest -Uri http://localhost:3002/health"
    Write-Host ""
    Write-Host "For AI tools configuration, use:"
    Write-Host "  $DockerDir\mcp-config.json"
}

# Main script logic
if (-not (Test-Docker)) {
    exit 1
}

switch ($Action) {
    "build" { Build-McpServer }
    "start" { Start-McpServer }
    "stop" { Stop-McpServer }
    "restart" { Restart-McpServer }
    "status" { Test-McpStatus }
    "logs" { Show-Logs }
    "config" { Show-Config }
}