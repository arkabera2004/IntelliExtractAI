#!/bin/bash

# IntelliExtract AI - Secure Setup Script with Gemini Configuration

set -e

echo "🚀 IntelliExtract AI - Secure Setup"
echo "===================================="

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

# Function to read API key securely
read_api_key() {
    echo -e "\n${BLUE}Enter your Gemini API Key (it will not be displayed):${NC}"
    read -s GEMINI_API_KEY
    if [ -z "$GEMINI_API_KEY" ]; then
        echo -e "${YELLOW}⚠️  API key cannot be empty${NC}"
        read_api_key
    fi
}

# Backend Setup
echo -e "\n${BLUE}Setting up Backend...${NC}"
cd "$PROJECT_ROOT/backend"

# Create venv if doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt > /dev/null 2>&1

# Configure .env
echo "Configuring environment..."
if [ ! -f ".env" ]; then
    cp .env.example .env

    # Ask for Gemini API Key
    read_api_key

    # Update .env with API key securely
    sed -i '' "s/^GEMINI_API_KEY=.*/GEMINI_API_KEY=$GEMINI_API_KEY/" .env

    echo -e "${GREEN}✓ .env configured with Gemini API key${NC}"
else
    echo "✓ .env already exists"
    # Ask if user wants to update API key
    read -p "Update Gemini API key? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        read_api_key
        sed -i '' "s/^GEMINI_API_KEY=.*/GEMINI_API_KEY=$GEMINI_API_KEY/" .env
        echo -e "${GREEN}✓ Gemini API key updated${NC}"
    fi
fi

# Test Gemini configuration
echo -e "\n${BLUE}Testing Gemini API configuration...${NC}"
python3 << 'EOF'
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv('GEMINI_API_KEY', '')

if not api_key or api_key == "your_gemini_api_key_here":
    print("❌ Gemini API key not configured")
    exit(1)

try:
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')

    # Test with a simple prompt
    response = model.generate_content("Say 'Gemini API is working' in exactly those words.")

    if response.text and "working" in response.text.lower():
        print("✅ Gemini API is working correctly!")
        print(f"Response: {response.text[:100]}")
    else:
        print("⚠️  Unexpected response from Gemini API")
        exit(1)

except Exception as e:
    print(f"❌ Error testing Gemini API: {str(e)}")
    exit(1)
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Gemini API validation passed${NC}"
else
    echo -e "${YELLOW}⚠️  Gemini API validation failed. Check your API key.${NC}"
    exit 1
fi

# Frontend Setup
echo -e "\n${BLUE}Setting up Frontend...${NC}"
cd "$PROJECT_ROOT/frontend"

echo "Installing npm dependencies..."
npm install > /dev/null 2>&1

# Configure .env.local
if [ ! -f ".env.local" ]; then
    cp .env.example .env.local
    echo -e "${GREEN}✓ Frontend .env.local created${NC}"
else
    echo "✓ .env.local already exists"
fi

# Summary
echo -e "\n${GREEN}✅ Setup Complete!${NC}"
echo -e "\n${BLUE}Next Steps:${NC}"
echo "1. Start Backend (from backend directory):"
echo "   ${YELLOW}source venv/bin/activate && python -m app.main${NC}"
echo ""
echo "2. Start Frontend (from frontend directory, new terminal):"
echo "   ${YELLOW}npm run dev${NC}"
echo ""
echo "3. Open in browser:"
echo "   ${YELLOW}http://localhost:5173${NC}"
echo ""
echo -e "${BLUE}Testing the Application:${NC}"
echo "1. Upload a PDF or image document"
echo "2. Select document type (Resume, Invoice, or Medical Report)"
echo "3. Wait for extraction to complete"
echo "4. View extracted data with confidence scores"
echo ""
echo -e "${BLUE}API Documentation:${NC}"
echo "   ${YELLOW}http://localhost:8000/docs${NC}"
echo ""
echo -e "${BLUE}Health Check:${NC}"
echo "   ${YELLOW}curl http://localhost:8000/health${NC}"
