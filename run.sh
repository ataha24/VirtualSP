#!/bin/bash
# Run the SP Simulation server

echo "🏥 Starting SP Simulation Server..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if needed
if [ ! -f "venv/.installed" ]; then
    echo "Installing dependencies..."
    pip install -r requirements-local.txt
    touch venv/.installed
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Copying from .env.example..."
    cp .env.example .env
    echo "Please edit .env with your API keys."
fi

# Run the server
echo "Starting server at http://localhost:8000"
python -m uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
