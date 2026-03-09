"""Configuration management using Pydantic settings."""
from typing import Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Environment
    environment: Literal["development", "staging", "production"] = "development"
    
    # Database
    database_url: str = Field(..., description="PostgreSQL connection URL")
    db_pool_min_size: int = Field(default=5, ge=1)
    db_pool_max_size: int = Field(default=20, ge=1)
    
    # Redis
    redis_url: str = Field(..., description="Redis connection URL")
    cache_ttl_seconds: int = Field(default=3600, ge=0)
    
    # Email IMAP
    imap_host: str = Field(..., description="IMAP server host")
    imap_port: int = Field(default=993, ge=1, le=65535)
    imap_user: str = Field(..., description="IMAP username")
    imap_password: str = Field(..., description="IMAP password")
    imap_poll_interval: int = Field(default=60, ge=1)
    
    # Email SMTP
    smtp_host: str = Field(..., description="SMTP server host")
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_user: str = Field(..., description="SMTP username")
    smtp_password: str = Field(..., description="SMTP password")
    
    # Google Cloud AI Platform
    gemini_project_id: str = Field(..., description="GCP project ID")
    gemini_location: str = Field(default="us-central1")
    gemini_api_key: str = Field(..., description="Gemini API key")
    gemini_model: str = Field(default="gemini-1.5-flash")
    
    # Pinecone
    pinecone_api_key: str = Field(..., description="Pinecone API key")
    pinecone_environment: str = Field(..., description="Pinecone environment")
    pinecone_index_name: str = Field(..., description="Pinecone index name")
    pinecone_namespace: str = Field(default="default")
    
    # Application
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    max_concurrent_emails: int = Field(default=10, ge=1, le=100)
    retry_max_attempts: int = Field(default=3, ge=1)
    retry_base_delay: float = Field(default=1.0, ge=0.1)
    retry_max_delay: float = Field(default=30.0, ge=1.0)
    
    # Escalation
    collector_email: str = Field(..., description="Human collector email for escalations")
    
    # Performance
    llm_timeout_seconds: int = Field(default=10, ge=1)
    rag_timeout_seconds: int = Field(default=5, ge=1)
    email_processing_timeout: int = Field(default=15, ge=1)
    
    @field_validator("db_pool_max_size")
    @classmethod
    def validate_pool_max_size(cls, v: int, info) -> int:
        """Ensure max pool size is greater than min pool size."""
        if "db_pool_min_size" in info.data and v < info.data["db_pool_min_size"]:
            raise ValueError("db_pool_max_size must be >= db_pool_min_size")
        return v
    
    def get_safe_dict(self) -> dict:
        """Return configuration as dict with sensitive values redacted."""
        config = self.model_dump()
        sensitive_keys = [
            "imap_password", "smtp_password", "gemini_api_key", 
            "pinecone_api_key", "database_url", "redis_url"
        ]
        for key in sensitive_keys:
            if key in config:
                config[key] = "***REDACTED***"
        return config


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def validate_required_config() -> None:
    """Validate that all required configuration is present on startup.
    
    Raises:
        ValueError: If required configuration is missing or invalid.
    """
    try:
        settings = get_settings()
        # Accessing the settings will trigger validation
        _ = settings.database_url
        _ = settings.redis_url
        _ = settings.imap_host
        _ = settings.gemini_api_key
        _ = settings.pinecone_api_key
    except Exception as e:
        raise ValueError(f"Configuration validation failed: {str(e)}") from e
