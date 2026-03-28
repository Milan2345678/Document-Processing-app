#!/bin/bash

# Quick test script to verify core functionality

echo "🧪 Running Application Tests..."
echo ""

# Backend tests
echo "📝 Running backend tests..."
cd backend

# Create test database
export DATABASE_URL="sqlite:///./test.db"

# Run pytest
python -m pytest tests/ -v --tb=short 2>/dev/null

if [ $? -eq 0 ]; then
    echo "✅ Backend tests passed"
else
    echo "❌ Backend tests failed"
    exit 1
fi

# Clean up test database
rm -f test.db

cd ..

echo ""
echo "✅ All tests passed!"
echo ""
echo "You can now run: docker-compose up -d"
