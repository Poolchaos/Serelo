# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Application configuration and settings management."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "serelo_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # S3/MinIO
    S3_ENDPOINT: str = "http://localhost:9000"
    S3_PUBLIC_ENDPOINT: str = "http://localhost:9000"  # Browser-accessible endpoint for presigned URLs
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET_NAME: str = "serelo-sources"

    # JWT Configuration
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Application
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # LLM Provider Configuration (Multi-provider support)
    OPENAI_API_KEY: str = ""  # Primary provider (required)
    OPENAI_DEFAULT_MODEL: str = "gpt-4o"
    ANTHROPIC_API_KEY: str = ""  # Fallback provider (optional but recommended)
    ANTHROPIC_DEFAULT_MODEL: str = "claude-sonnet-4-6"
    GOOGLE_API_KEY: str = ""  # Secondary fallback (optional)
    GOOGLE_DEFAULT_MODEL: str = "gemini-2.0-flash"
    LLM_PROVIDER: str = "openai"  # Primary provider
    LLM_PROVIDER_FALLBACK_CHAIN: str = "openai,anthropic,google"  # Comma-separated fallback order

    # System Safeguards (Release 0.5)
    MAX_PENDING_JOBS: int = 2000  # Maximum pending jobs across all users
    JOB_TIMEOUT_MINUTES: int = 5  # Job timeout in minutes
    BULK_GENERATION_RATE_LIMIT: str = "3/hour"  # Rate limit for bulk operations
    MAX_BULK_POSTS_PER_REQUEST: int = 500  # Maximum posts per bulk request

    # Paystack Configuration (South African billing)
    PAYSTACK_SECRET_KEY: str = ""
    PAYSTACK_PUBLIC_KEY: str = ""

    # Email Configuration
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@serelo.co.za"
    EMAIL_FROM_NAME: str = "Serelo"

    # Frontend Configuration
    FRONTEND_URL: str = "http://localhost:3000"

    # Sentry Configuration (Error Tracking & Observability)
    SENTRY_DSN: str = ""  # Sentry project DSN
    SENTRY_ENVIRONMENT: str | None = None  # Defaults to ENVIRONMENT if not set
    SENTRY_TRACES_SAMPLE_RATE: float = 0.1  # 10% transaction sampling
    SENTRY_PROFILES_SAMPLE_RATE: float = 0.1  # 10% profiling sampling

    # PostHog Configuration (Product Analytics)
    POSTHOG_API_KEY: str = ""  # PostHog project API key
    POSTHOG_HOST: str = "https://us.i.posthog.com"  # PostHog instance URL (US cloud default)

    # OAuth User Authentication (Google/GitHub/Microsoft login)
    GOOGLE_AUTH_CLIENT_ID: str = ""
    GOOGLE_AUTH_CLIENT_SECRET: str = ""
    GITHUB_AUTH_CLIENT_ID: str = ""
    GITHUB_AUTH_CLIENT_SECRET: str = ""
    MICROSOFT_AUTH_CLIENT_ID: str = ""
    MICROSOFT_AUTH_CLIENT_SECRET: str = ""
    OAUTH_STATE_SECRET: str = ""  # Secret for signing state tokens (HMAC)

    # Encryption Configuration
    # Used for encrypting sensitive data at rest (OAuth tokens, WordPress passwords, etc.)
    # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    ENCRYPTION_KEY: str = ""  # Base64-encoded Fernet key

    @model_validator(mode="after")
    def _reject_default_s3_creds_in_production(self) -> "Settings":
        """Reject insecure default S3 credentials in production."""
        if self.ENVIRONMENT == "production":
            if self.S3_ACCESS_KEY == "minioadmin" or self.S3_SECRET_KEY == "minioadmin":
                raise ValueError(
                    "SECURITY: S3_ACCESS_KEY / S3_SECRET_KEY must not use default "
                    "'minioadmin' credentials in production. Set proper credentials "
                    "via environment variables."
                )
        return self

    model_config = SettingsConfigDict(
        env_file="../.env",  # Look in project root
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()


def get_settings() -> Settings:
    """Get application settings instance."""
    return settings
