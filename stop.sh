#!/bin/bash

echo "========================================"
echo "   Online Exam System - Stop Script"
echo "========================================"
echo ""

# Find process running on port 5000
echo "[1/2] Finding Flask server process..."
PID=$(lsof -t -i:5000 2>/dev/null)

if [ -n "$PID" ]; then
    echo "[Info] Found Flask server process with PID: $PID"
    echo "[2/2] Stopping server..."
    kill -9 $PID 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "[Done] Server stopped successfully"
    else
        echo "[Error] Failed to stop server"
    fi
else
    echo "[Info] No Flask server found running on port 5000"
fi

echo ""
echo "========================================"
echo "   Server status: Stopped"
echo "========================================"
echo ""
read -p "Press Enter to exit..."
