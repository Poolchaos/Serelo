# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Main FastAPI application entry point."""
import os
import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi_csrf_protect import CsrfProtect
from fastapi_csrf_protect.exceptions import CsrfProtectError

from app.api.v1 import auth, users, projects, sources, jobs, posts, events, admin_bulk, billing, links, social, incidents, test, status, organizations, invitations, prompt_templates, health, wordpress, analytics, white_label, citations, advanced_rag
from app.routers import templates
from app.core.config import settings
from app.core.csrf import csrf_settings
from app.core.rate_limit import limiter
from app.core.s3 import s3_client
from app.core.sentry import init_sentry, set_user_context, clear_user_context
from app.db.mongodb import connect_to_mongo, close_mongo_connection, check_database_health
from app.db.redis_client import check_redis_health, close_redis_connection
from app.db.redis import connect_to_redis, close_redis_connection
from app.db.init_indexes import ensure_incident_indexes, ensure_template_indexes
from app.middleware.security import SecurityHeadersMiddleware
from app.middleware.request_size import RequestSizeLimitMiddleware
from app.middleware.rate_limiting import GlobalRateLimitMiddleware

logger = logging.getLogger(__name__)
from app.middleware.nosql_protection import NoSQLInjectionMiddleware
from app.middleware.session_activity import SessionActivityMiddleware
from app.middleware.sentry_context import SentryContextMiddleware
from app.tasks.background import start_background_tasks, stop_background_tasks
from app.monitoring.bulk_monitoring import setup_monitoring

# Prometheus instrumentation
from prometheus_fastapi_instrumentator import Instrumentator

# Initialize Sentry for error tracking (before creating FastAPI app)
init_sentry()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events.

    Handles database connection initialization on startup and cleanup on shutdown.
    """
    # Startup
    print("🚀 Starting Serelo API...")

    # CRITICAL: Validate production configuration
    if settings.ENVIRONMENT == "production":
        print("🔒 Validating production configuration...")
        validation_errors = []

        # JWT Secret validation
        if not settings.JWT_SECRET_KEY or len(settings.JWT_SECRET_KEY) < 32:
            validation_errors.append("JWT_SECRET_KEY must be at least 32 characters")
        if "CHANGE_ME" in settings.JWT_SECRET_KEY:
            validation_errors.append("JWT_SECRET_KEY contains placeholder value")

        # OpenAI API Key validation
        # Check if at least one LLM provider is configured
        has_openai = bool(settings.OPENAI_API_KEY)
        has_anthropic = bool(settings.ANTHROPIC_API_KEY)
        has_google = bool(settings.GOOGLE_API_KEY)

        if not (has_openai or has_anthropic or has_google):
            validation_errors.append("At least one LLM provider API key is required (OPENAI_API_KEY, ANTHROPIC_API_KEY, or GOOGLE_API_KEY)")

        # Validate OpenAI key format if provided
        if has_openai and not settings.OPENAI_API_KEY.startswith("sk-"):
            validation_errors.append("OPENAI_API_KEY format is invalid (must start with 'sk-')")

        # Log which providers are available
        available_providers = []
        if has_openai:
            available_providers.append("OpenAI")
        if has_anthropic:
            available_providers.append("Anthropic")
        if has_google:
            available_providers.append("Google")

        if available_providers:
            logger.info(f"LLM providers configured: {', '.join(available_providers)}")

        # Paystack validation (required for billing)
        if not settings.PAYSTACK_SECRET_KEY:
            validation_errors.append("PAYSTACK_SECRET_KEY is required for billing")
        elif not settings.PAYSTACK_SECRET_KEY.startswith("sk_"):
            validation_errors.append("PAYSTACK_SECRET_KEY format is invalid (must start with 'sk_')")

        if not settings.PAYSTACK_PUBLIC_KEY:
            validation_errors.append("PAYSTACK_PUBLIC_KEY is required for billing")
        elif not settings.PAYSTACK_PUBLIC_KEY.startswith("pk_"):
            validation_errors.append("PAYSTACK_PUBLIC_KEY format is invalid (must start with 'pk_')")

        # Redis password validation
        if "CHANGE_ME" in settings.REDIS_URL:
            validation_errors.append("REDIS_URL contains placeholder password")

        # Frontend URL validation
        if not settings.FRONTEND_URL or settings.FRONTEND_URL == "http://localhost:3000":
            validation_errors.append("FRONTEND_URL must be set to production domain")

        if validation_errors:
            error_msg = "\n".join([f"  ❌ {err}" for err in validation_errors])
            raise RuntimeError(
                f"🚨 PRODUCTION CONFIGURATION ERRORS:\n{error_msg}\n\n"
                "Fix these issues before starting in production mode."
            )

        print("✅ Production configuration validated")

    await connect_to_mongo()
    await connect_to_redis()

    # Ensure database indexes exist
    print("🔧 Ensuring database indexes...")
    try:
        await ensure_incident_indexes()
        await ensure_template_indexes()
        print("✅ Database indexes verified")
    except Exception as e:
        print(f"⚠️  Warning: Failed to create indexes: {e}")

    # RT-26: Ensure data retention TTL indexes
    print("🗑️  Ensuring data retention TTL indexes...")
    try:
        db = get_database()
        # audit_logs: 90-day retention
        await db.audit_logs.create_index(
            "timestamp", expireAfterSeconds=90 * 24 * 3600, name="ttl_audit_90d"
        )
        # jobs: 30-day retention
        await db.jobs.create_index(
            "createdAt", expireAfterSeconds=30 * 24 * 3600, name="ttl_jobs_30d"
        )
        # link_checks: 7-day retention
        await db.link_checks.create_index(
            "checked_at", expireAfterSeconds=7 * 24 * 3600, name="ttl_links_7d"
        )
        print("✅ TTL indexes verified")
    except Exception as e:
        print(f"⚠️  Warning: Failed to create TTL indexes: {e}")

    # Initialize S3/MinIO bucket
    print("📦 Initializing S3/MinIO storage...")
    try:
        await s3_client.ensure_bucket_exists()
        print(f"✅ S3 bucket '{s3_client.bucket_name}' ready")
    except Exception as e:
        print(f"⚠️  Warning: Failed to initialize S3 bucket: {e}")

    # Start background tasks
    print("🔄 Starting background maintenance tasks...")
    try:
        await start_background_tasks()
        print("✅ Background tasks started")
    except Exception as e:
        print(f"⚠️  Warning: Failed to start background tasks: {e}")

    # Initialize monitoring
    print("📊 Initializing monitoring and logging...")
    try:
        setup_monitoring()
        print("✅ Monitoring initialized")
    except Exception as e:
        print(f"⚠️  Warning: Failed to initialize monitoring: {e}")

    yield
    # Shutdown
    print("🛑 Shutting down Serelo API...")

    # Flush analytics and error tracking before stopping services
    try:
        from app.services.analytics import analytics_service
        analytics_service.shutdown()
    except Exception:
        pass  # Ignore errors during shutdown

    try:
        import sentry_sdk
        sentry_sdk.flush(timeout=2.0)
    except Exception:
        pass  # Ignore errors during shutdown

    await stop_background_tasks()
    await close_redis_connection()
    await close_mongo_connection()

    # Disable logging after services are stopped to prevent shutdown errors
    logging.root.handlers = []


app = FastAPI(
    title="Serelo API",
    description="World-class, SEO-driven content automation with verifiable accuracy",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add rate limiting state and exception handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CSRF protection - configure load_config before using CsrfProtect
@CsrfProtect.load_config
def get_csrf_config():
    """Load CSRF configuration for the application."""
    return csrf_settings

# CSRF protection exception handler
@app.exception_handler(CsrfProtectError)
async def csrf_protect_exception_handler(request: Request, exc: CsrfProtectError):
    """Handle CSRF protection errors with 403 Forbidden.

    Args:
        request: The HTTP request that failed CSRF validation
        exc: The CSRF protection exception

    Returns:
        JSONResponse with 403 status and error details
    """
    return JSONResponse(
        status_code=403,
        content={
            "detail": {
                "code": "CSRF_TOKEN_INVALID",
                "message": str(exc),
            }
        }
    )

# Global exception handler for debugging
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions with detailed logging.

    Args:
        request: The HTTP request that caused the exception
        exc: The exception that was raised

    Returns:
        JSONResponse with 500 status and error details
    """
    # Log full stack trace
    logger.error(f"Unhandled exception for {request.method} {request.url}")
    logger.error(f"Exception type: {type(exc).__name__}")
    logger.error(f"Exception message: {str(exc)}")
    logger.error(f"Full traceback:\n{traceback.format_exc()}")

    # GAMMA-16: Only include error detail in development; omit key entirely in production
    error_content = {
        "code": "INTERNAL_SERVER_ERROR",
        "message": "An internal server error occurred",
    }
    if settings.ENVIRONMENT == "development":
        error_content["error"] = str(exc)

    return JSONResponse(
        status_code=500,
        content={"detail": error_content}
    )

# CORS middleware configuration
# In production, restrict to specific frontend domains
# NOTE: Cannot use ["*"] with allow_credentials=True, must specify exact origins
allowed_origins = (
    [
        settings.FRONTEND_URL,
        "http://localhost:3000",
        "http://localhost:3003",
        "http://localhost:5173",
    ] if settings.ENVIRONMENT == "development"
    else [
        settings.FRONTEND_URL,
        "https://app.serelo.co.za",
    ]
)

# CRITICAL SECURITY CHECK: Prevent wildcard CORS in production
if settings.ENVIRONMENT == "production" and "*" in allowed_origins:
    raise RuntimeError(
        "SECURITY ERROR: Wildcard CORS ('*') is not allowed in production with credentials. "
        "Set ENVIRONMENT to a non-development value or configure specific FRONTEND_URL."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    # GAMMA-14: Explicit methods and headers instead of wildcard
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "Accept", "X-CSRF-Token", "X-CSRFToken"],
)

# Security headers middleware - adds CSP, X-Frame-Options, etc.
app.add_middleware(SecurityHeadersMiddleware)

# Sentry context middleware - attaches user info to error reports
app.add_middleware(SentryContextMiddleware)

# Session activity tracking middleware - updates last_activity for authenticated requests
app.add_middleware(SessionActivityMiddleware)

# Request size limit middleware - prevents DoS from oversized requests
app.add_middleware(RequestSizeLimitMiddleware)

# NoSQL injection protection middleware - sanitizes query parameters
app.add_middleware(NoSQLInjectionMiddleware)

# Global rate limiting middleware - baseline protection for all endpoints
# Authenticated: 1000/hour, Unauthenticated: 100/hour
app.add_middleware(GlobalRateLimitMiddleware, limiter=limiter)

# Prometheus metrics instrumentation
# This automatically tracks HTTP request metrics
Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

# Include API routers
app.include_router(health.router, prefix="/api/v1")  # Health check endpoints (load balancer probes)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(sources.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(posts.router, prefix="/api/v1")  # Release 0.5
app.include_router(events.router, prefix="/api/v1")  # SSE real-time updates
app.include_router(admin_bulk.router, prefix="/api/v1")  # Admin endpoints for bulk generation
app.include_router(billing.router, prefix="/api/v1")  # Billing and subscription endpoints
app.include_router(links.router, prefix="/api/v1")  # Link library management (Release 0.6)
app.include_router(social.router, prefix="/api/v1")  # Social media account management
app.include_router(incidents.router, prefix="/api/v1")  # Security incident management and breach register
app.include_router(templates.router, prefix="/api/v1")  # Content templates (custom templates for STARTER+)
app.include_router(prompt_templates.router, prefix="/api/v1")  # Prompt templates for multi-LLM generation (Release 3.0)
app.include_router(status.router, prefix="/api/v1")  # System status and health monitoring
app.include_router(organizations.router, prefix="/api/v1")  # Organization management (Release 2.0)
app.include_router(invitations.router, prefix="/api/v1")  # Organization invitations (Release 2.0)
app.include_router(wordpress.router, prefix="/api/v1")  # WordPress integration (Release 2.1)
app.include_router(analytics.router, prefix="/api/v1")  # Usage analytics and fair use monitoring (Phase 4)
app.include_router(white_label.router, prefix="/api/v1")  # White-label and client management (Phase 5)
app.include_router(citations.router, prefix="/api/v1")  # Citation tracking and source attribution (Phase 6)
app.include_router(advanced_rag.router, prefix="/api/v1")  # Advanced RAG: vector search, knowledge graph, semantic caching (Phase 7)
# RT-05 FIX: Only register test utilities in non-production environments
if settings.ENVIRONMENT != "production":
    app.include_router(test.router, prefix="/api/v1")  # Test utilities for E2E testing


@app.get(
    "/health",
    tags=["Health"],
    summary="Health check endpoint",
    responses={
        200: {
            "description": "Service is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "mongodb": True,
                        "redis": False,
                    }
                }
            },
        }
    },
)
async def health_check():
    """Check the health status of the API and its dependencies.

    Returns:
        Dictionary with overall status and individual service health checks
    """
    mongodb_healthy = await check_database_health()
    redis_healthy = await check_redis_health()

    status = "healthy" if (mongodb_healthy and redis_healthy) else "degraded"

    return {
        "status": status,
        "mongodb": mongodb_healthy,
        "redis": redis_healthy,
    }


@app.get(
    "/",
    tags=["Root"],
    summary="API root endpoint",
)
async def root():
    """Root endpoint providing basic API information.

    Returns:
        Welcome message and API documentation links
    """
    return {
        "message": "Serelo API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }
