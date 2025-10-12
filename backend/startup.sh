#!/bin/bash
# Startup script for API container
# Runs database seeding before starting the API server

echo "🚀 Starting Serelo API..."

# Run database seeding
echo "🌱 Seeding database with test data and subscriptions..."
python seed_test_data.py

# Start the API server
echo "✨ Starting FastAPI server..."
exec "$@"
