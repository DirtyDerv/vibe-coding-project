#!/bin/bash

# Supabase MCP Server Management Script

DOCKER_DIR="C:/Users/woody/OneDrive/Documents/AI/Vibe Coding/docker"
COMPOSE_FILE="$DOCKER_DIR/docker-compose.yml"
ENV_FILE="$DOCKER_DIR/.env"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
}

build_mcp_server() {
    print_status "Building Supabase MCP Server container..."
    cd "$DOCKER_DIR"
    
    docker-compose build mcp-server
    
    if [ $? -eq 0 ]; then
        print_success "MCP Server container built successfully"
    else
        print_error "Failed to build MCP Server container"
        exit 1
    fi
}

start_mcp_server() {
    print_status "Starting Supabase MCP Server..."
    cd "$DOCKER_DIR"
    
    # Start just the MCP server and its dependencies
    docker-compose up -d mcp-server
    
    if [ $? -eq 0 ]; then
        print_success "MCP Server started successfully"
        print_status "MCP Server is available at: http://localhost:3002"
        print_status "Health check: http://localhost:3002/health"
        print_status "Configuration: http://localhost:3002/config"
    else
        print_error "Failed to start MCP Server"
        exit 1
    fi
}

stop_mcp_server() {
    print_status "Stopping Supabase MCP Server..."
    cd "$DOCKER_DIR"
    
    docker-compose stop mcp-server
    
    if [ $? -eq 0 ]; then
        print_success "MCP Server stopped successfully"
    else
        print_error "Failed to stop MCP Server"
        exit 1
    fi
}

restart_mcp_server() {
    print_status "Restarting Supabase MCP Server..."
    stop_mcp_server
    start_mcp_server
}

check_mcp_status() {
    print_status "Checking MCP Server status..."
    cd "$DOCKER_DIR"
    
    # Check if container is running
    if docker-compose ps mcp-server | grep -q "Up"; then
        print_success "MCP Server is running"
        
        # Test health endpoint
        if curl -s http://localhost:3002/health > /dev/null; then
            print_success "MCP Server health check passed"
        else
            print_warning "MCP Server is running but health check failed"
        fi
    else
        print_error "MCP Server is not running"
    fi
}

show_logs() {
    print_status "Showing MCP Server logs..."
    cd "$DOCKER_DIR"
    
    docker-compose logs -f mcp-server
}

show_config() {
    print_status "MCP Server Configuration:"
    echo
    echo "Endpoints:"
    echo "  Health: http://localhost:3002/health"
    echo "  Info: http://localhost:3002/info"
    echo "  Config: http://localhost:3002/config"
    echo "  MCP: http://localhost:3002/mcp"
    echo
    echo "To test the server:"
    echo "  curl http://localhost:3002/health"
    echo
    echo "For AI tools configuration, use:"
    echo "  $(pwd)/mcp-config.json"
}

case "$1" in
    build)
        check_docker
        build_mcp_server
        ;;
    start)
        check_docker
        start_mcp_server
        ;;
    stop)
        check_docker
        stop_mcp_server
        ;;
    restart)
        check_docker
        restart_mcp_server
        ;;
    status)
        check_docker
        check_mcp_status
        ;;
    logs)
        check_docker
        show_logs
        ;;
    config)
        show_config
        ;;
    *)
        echo "Usage: $0 {build|start|stop|restart|status|logs|config}"
        echo
        echo "Commands:"
        echo "  build    - Build the MCP server container"
        echo "  start    - Start the MCP server"
        echo "  stop     - Stop the MCP server"
        echo "  restart  - Restart the MCP server"
        echo "  status   - Check MCP server status"
        echo "  logs     - Show MCP server logs"
        echo "  config   - Show configuration information"
        exit 1
        ;;
esac