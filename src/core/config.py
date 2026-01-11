"""
Core configuration module.

Loads settings from environment variables using Pydantic Settings.
"""

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "AI Ticket Intelligence"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development, staging, production

    # API
    API_V1_PREFIX: str = "/api/v1"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 1

    # CORS
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Database - PostgreSQL
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "ticket_intelligence"

    @property
    def database_url(self) -> str:
        """PostgreSQL connection URL."""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def database_url_sync(self) -> str:
        """PostgreSQL connection URL for synchronous operations (Alembic)."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # MongoDB (Audit Logs)
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "ticket_audit"
    MONGO_USER: Optional[str] = None
    MONGO_PASSWORD: Optional[str] = None

    @property
    def mongo_connection_string(self) -> str:
        """MongoDB connection string."""
        if self.MONGO_USER and self.MONGO_PASSWORD:
            return (
                f"mongodb://{self.MONGO_USER}:{self.MONGO_PASSWORD}"
                f"@{self.MONGO_URI.replace('mongodb://', '')}"
            )
        return self.MONGO_URI

    # Redis (Caching)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    @property
    def redis_url(self) -> str:
        """Redis connection URL."""
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # Vector Store
    VECTOR_DIMENSION: int = 1536  # OpenAI text-embedding-3-small
    VECTOR_SIMILARITY_THRESHOLD: float = 0.7
    VECTOR_INDEX_TYPE: str = "ivfflat"  # or "hnsw"

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_CHAT_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_TEMPERATURE: float = 0.3
    OPENAI_MAX_TOKENS: int = 2000
    OPENAI_TIMEOUT: int = 30  # seconds

    # Notion
    NOTION_API_KEY: str = ""
    NOTION_DATABASE_ID: str = ""  # Main tickets database
    NOTION_TICKETS_DATABASE_ID: str = ""
    NOTION_POLICIES_DATABASE_ID: Optional[str] = None
    NOTION_WEBHOOK_SECRET: Optional[str] = None  # For webhook signature validation
    NOTION_SYNC_INTERVAL_MINUTES: int = 5

    # RAG Settings
    RAG_CHUNK_SIZE: int = 512
    RAG_CHUNK_OVERLAP: int = 128
    RAG_TOP_K: int = 5
    RAG_RERANK_TOP_K: int = 3
    RAG_CONTEXT_MAX_LENGTH: int = 4000

    # Business Rules
    RULES_ENGINE_ENABLED: bool = True
    RULES_PRIORITY_OVERRIDE_AI: bool = True  # Rules always take precedence

    # Confidence Thresholds
    CONFIDENCE_VERY_HIGH: float = 0.90
    CONFIDENCE_HIGH: float = 0.75
    CONFIDENCE_MEDIUM: float = 0.60
    CONFIDENCE_LOW: float = 0.40

    # Confidence Weights
    CONFIDENCE_WEIGHT_POLICY_MATCH: float = 0.7
    CONFIDENCE_WEIGHT_LLM_CONSISTENCY: float = 0.3

    # Caching
    CACHE_TTL_SECONDS: int = 3600  # 1 hour
    CACHE_ENABLED: bool = True

    # Logging
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_FORMAT: str = "json"  # json or text

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60

    # Monitoring
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090


# Global settings instance
settings = Settings()
