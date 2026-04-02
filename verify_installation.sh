#!/bin/bash
# Verify the agent installation is complete

echo "========================================"
echo "Bittensor Subnet 36 Agent - Verification"
echo "========================================"
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

PASS=0
FAIL=0

check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} $1"
        ((PASS++))
    else
        echo -e "${RED}✗${NC} $1 (MISSING)"
        ((FAIL++))
    fi
}

check_dir() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}✓${NC} $1/"
        ((PASS++))
    else
        echo -e "${RED}✗${NC} $1/ (MISSING)"
        ((FAIL++))
    fi
}

echo "Python Modules:"
check_file "main.py"
check_file "agent.py"
check_file "llm_client.py"
check_file "html_parser.py"
check_file "action_builder.py"
check_file "constraint_parser.py"
check_file "shortcuts.py"
check_file "state_tracker.py"
check_file "models.py"
check_file "prompts.py"
check_file "config.py"
check_file "test_agent.py"

echo ""
echo "Configuration:"
check_file "requirements.txt"
check_file ".env.example"
check_file ".gitignore"
check_file "Dockerfile"
check_file "docker-compose.yml"
check_file "run.sh"

echo ""
echo "Documentation:"
check_file "README.md"
check_file "QUICKSTART.md"
check_file "ARCHITECTURE.md"
check_file "DEPLOYMENT_CHECKLIST.md"
check_file "INDEX.md"
check_file "BUILD_SUMMARY.md"

echo ""
echo "========================================"
echo "Results: ${GREEN}${PASS} passed${NC}, ${RED}${FAIL} failed${NC}"
echo "========================================"

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓ All files present!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Read QUICKSTART.md for setup instructions"
    echo "2. Copy .env.example to .env and add your API key"
    echo "3. Run: docker-compose up --build"
    echo "4. Or: python main.py (with local Python)"
    exit 0
else
    echo -e "${RED}✗ Some files are missing!${NC}"
    exit 1
fi
