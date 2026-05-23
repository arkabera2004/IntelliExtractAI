#!/bin/bash

# IntelliExtract AI - Automated Setup Script
# Runs on macOS/Linux

set -e

echo "🚀 IntelliExtract AI - Setup Script"
echo "===================================="

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check Python
echo -e "${BLUE}✓ Checking Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3 not found. Please install Python 3.9+${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | awk '{print $2}')
echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"

# Check Node
echo -e "${BLUE}✓ Checking Node.js...${NC}"
if ! command -v node &> /dev/null; then
    echo -e "${RED}✗ Node.js not found. Please install Node.js 18+${NC}"
    exit 1
fi
NODE_VERSION=$(node --version)
echo -e "${GREEN}✓ Node.js $NODE_VERSION found${NC}"

# Backend Setup
echo -e "\n${BLUE}Setting up Backend...${NC}"
cd backend

# Create venv
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Setup .env
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo -e "${YELLOW}⚠️  Update .env with your GEMINI_API_KEY${NC}"
fi

cd ..

# Frontend Setup
echo -e "\n${BLUE}Setting up Frontend...${NC}"
cd frontend

# Install dependencies
echo "Installing npm dependencies..."
npm install

# Setup .env.local
if [ ! -f ".env.local" ]; then
    echo "Creating .env.local file..."
    cp .env.example .env.local
fi

cd ..

echo -e "\n${GREEN}✓ Setup complete!${NC}"
echo -e "\n${BLUE}Next steps:${NC}"
echo "1. Edit backend/.env and add your GEMINI_API_KEY"
echo "2. Start backend: cd backend && source venv/bin/activate && python -m app.main"
echo "3. Start frontend (new terminal): cd frontend && npm run dev"
echo "4. Open http://localhost:5173"
