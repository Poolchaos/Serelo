FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
# Using pip cache mount for faster rebuilds
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# Copy application code and tests
COPY app/ ./app/
COPY tests/ ./tests/
COPY pyproject.toml .
COPY verify_setup.py .
COPY seed_test_data.py .
COPY update_quota_from_subscription.py .
COPY test_sentry_integration.py .
COPY startup.sh .

# Make startup script executable
RUN chmod +x startup.sh

# Expose port
EXPOSE 8000

# Run the application with startup script
ENTRYPOINT ["./startup.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
