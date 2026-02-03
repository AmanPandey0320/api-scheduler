#!/bin/bash
# Quick start script for API Scheduler

set -e

echo "🚀 API Scheduler - Quick Start"
echo "================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install it first."
    exit 1
fi

# Check if PostgreSQL is running
echo "Checking PostgreSQL connection..."
if ! psql -h localhost -U postgres -d api_scheduler -c "SELECT 1" 2>/dev/null; then
    echo "⚠️  PostgreSQL database not found. Starting with Docker..."
    
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker is not installed. Please install Docker or PostgreSQL."
        exit 1
    fi
    
    docker-compose up -d postgres
    sleep 5
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Copy .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file..."
    cp .env.example .env
fi

# Run the application
echo "✅ Starting API Scheduler..."
echo "📍 Access the API at: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
