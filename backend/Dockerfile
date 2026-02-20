# ---- Build stage (compile dependencies, then discard gcc) ----
FROM python:3.11-slim AS builder

WORKDIR /app

# Install system dependencies needed for compilation only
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

# ---- Runtime stage (no gcc, no test files, no debug scripts) ----
FROM python:3.11-slim AS runtime

WORKDIR /app

# Copy installed Python packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy ONLY production application code — no tests, no debug scripts
# (DELTA-05: multi-stage build, GAMMA-12: exclude debug scripts, BETA-22: exclude test utils)
COPY app/ ./app/
COPY pyproject.toml .
COPY seed_system_templates.py .
COPY download_models.py .
COPY startup.sh .

# Make startup script executable
RUN chmod +x startup.sh

# RT-20: Run as non-root user for security
RUN useradd -m -r appuser && chown -R appuser:appuser /app
USER appuser

# DELTA-15: Graceful shutdown signal
STOPSIGNAL SIGTERM

# Expose port
EXPOSE 8000

# Run the application with startup script
ENTRYPOINT ["./startup.sh"]
# DELTA-01: Remove --reload, use multi-worker for production concurrency
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
