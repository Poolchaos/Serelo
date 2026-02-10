# ============================================================
# Stage 1: Build dependencies (gcc needed for C extensions)
# ============================================================
FROM python:3.11-slim AS builder

WORKDIR /build

# Install build tools needed for C extensions (bcrypt, lxml, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install CPU-only PyTorch FIRST to prevent sentence-transformers
# from pulling the full CUDA build (~4 GB of GPU libraries).
# CPU-only torch is ~200 MB — this server has no GPU.
RUN pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies (torch already satisfied above)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# ============================================================
# Stage 2: Lean runtime image (no gcc, no build artifacts)
# ============================================================
FROM python:3.11-slim

WORKDIR /app

# Copy installed Python packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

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
