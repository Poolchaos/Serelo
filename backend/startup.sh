#!/bin/bash
# Startup script for API container
# Runs database seeding before starting the API server

echo "🚀 Starting Serelo API..."

# Pre-download ML models (optional, won't fail if it errors)
echo "📦 Pre-downloading ML models..."
python download_models.py || echo "⚠️  Model download failed, using fallbacks"

# Run database seeding
echo "🌱 Seeding database with test data and subscriptions..."
python seed_test_data.py

# Seed system templates
echo "📝 Seeding system templates..."
python seed_system_templates.py || echo "⚠️  Template seeding failed, continuing anyway"

# Start the API server
echo "✨ Starting FastAPI server..."
exec "$@"
