FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .

# Install CPU-only PyTorch FIRST to prevent sentence-transformers
# from pulling the full CUDA build (~4 GB of GPU libraries).
# CPU-only torch is ~200 MB — this server has no GPU.
RUN pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies (torch already satisfied above)
# Using pip cache mount for faster rebuilds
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

# RT-20: Run as non-root user for security
RUN useradd -m -r appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Run the application with startup script
ENTRYPOINT ["./startup.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
