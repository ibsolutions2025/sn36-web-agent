#!/bin/bash
# Run script for the Bittensor Subnet 36 Agent

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}====================================================${NC}"
echo -e "${GREEN}Bittensor Subnet 36 Web Automation Agent${NC}"
echo -e "${GREEN}====================================================${NC}"

# Check if Docker is available
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✓ Docker found${NC}"
    DOCKER_AVAILABLE=true
else
    echo -e "${YELLOW}✗ Docker not found${NC}"
    DOCKER_AVAILABLE=false
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}! .env file not found${NC}"
    echo -e "${YELLOW}Creating from .env.example...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}⚠ Please edit .env and add your OPENAI_API_KEY${NC}"
    exit 1
fi

# Check if OPENAI_API_KEY is set
if ! grep -q "OPENAI_API_KEY=sk-" .env; then
    echo -e "${RED}✗ OPENAI_API_KEY not configured in .env${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Configuration found${NC}"

# Parse command line arguments
MODE=${1:-"docker"}

if [ "$MODE" == "docker" ] && [ "$DOCKER_AVAILABLE" == "true" ]; then
    echo -e "${GREEN}Starting with Docker Compose...${NC}"
    docker-compose up --build

elif [ "$MODE" == "local" ] || [ "$DOCKER_AVAILABLE" == "false" ]; then
    echo -e "${GREEN}Starting with local Python...${NC}"

    # Check Python version
    if ! command -v python3.11 &> /dev/null; then
        echo -e "${RED}✗ Python 3.11 not found${NC}"
        echo "Install Python 3.11 or use Docker mode"
        exit 1
    fi

    echo -e "${GREEN}✓ Python 3.11 found${NC}"

    # Create venv if it doesn't exist
    if [ ! -d "venv" ]; then
        echo -e "${GREEN}Creating virtual environment...${NC}"
        python3.11 -m venv venv
    fi

    # Activate venv
    source venv/bin/activate

    # Install dependencies
    echo -e "${GREEN}Installing dependencies...${NC}"
    pip install -q -r requirements.txt

    # Load environment
    set -a
    source .env
    set +a

    # Run tests
    echo -e "${GREEN}Running tests...${NC}"
    python test_agent.py

    # Start server
    echo -e "${GREEN}Starting server on port ${PORT:-8000}...${NC}"
    python main.py

elif [ "$MODE" == "test" ]; then
    echo -e "${GREEN}Running tests...${NC}"

    if [ "$DOCKER_AVAILABLE" == "true" ]; then
        docker-compose run --rm agent python test_agent.py
    else
        source venv/bin/activate
        set -a
        source .env
        set +a
        python test_agent.py
    fi

elif [ "$MODE" == "help" ]; then
    echo "Usage: ./run.sh [MODE]"
    echo ""
    echo "Modes:"
    echo "  docker     Start with Docker Compose (default)"
    echo "  local      Start with local Python"
    echo "  test       Run tests"
    echo "  help       Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./run.sh docker    # Use Docker (recommended)"
    echo "  ./run.sh local     # Use local Python"
    echo "  ./run.sh test      # Run tests"

else
    echo -e "${RED}Unknown mode: $MODE${NC}"
    echo "Use './run.sh help' for usage information"
    exit 1
fi
