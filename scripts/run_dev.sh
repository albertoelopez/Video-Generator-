#!/bin/bash

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

cleanup() {
    echo "Shutting down..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

echo "Starting API server on http://localhost:8000..."
python run_api.py &
BACKEND_PID=$!

sleep 2

echo "Starting React frontend on http://localhost:3000..."
cd frontend && npm run dev &
FRONTEND_PID=$!

echo ""
echo "======================================"
echo "  AI Video Generator is running!"
echo "======================================"
echo ""
echo "  Frontend: http://localhost:3000"
echo "  API:      http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "  Press Ctrl+C to stop"
echo ""

wait
