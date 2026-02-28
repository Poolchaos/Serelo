#!/bin/bash
# Startup script for API container
# Runs database seeding before starting the API server

echo "Starting Serelo API..."

# Pre-download ML models (optional, won't fail if it errors)
echo "Pre-downloading ML models..."
python download_models.py || echo "Model download failed, using fallbacks"

# DELTA-04/BETA-24: Only seed test data in non-production environments
if [ "$ENVIRONMENT" != "production" ]; then
    echo "Seeding database with test data (non-production)..."
    python seed_test_data.py || echo "Test data seeding skipped"
else
    echo "Production environment detected - skipping test data seeding"
fi

# Seed system templates (safe for all environments)
echo "Seeding system templates..."
python seed_system_templates.py || echo "Template seeding failed, continuing anyway"

# Start the API server
echo "Starting FastAPI server..."
exec "$@"
