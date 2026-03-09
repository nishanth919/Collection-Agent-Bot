"""Structured JSON logging for the Collections Agent."""
import json
import logging
import sys
from datetime import datetime
from typing import Any


class JSONFormatter(logging.Formatter):
    """Custom formatter that outputs logs in JSON format."""
    
    SENSITIVE_KEYS = {
        "password", "api_key", "token", "secret", "credential",
        "imap_password", "smtp_password", "gemini_api_key", "pinecone_api_key"
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON with sensitive value redaction."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "component": record.name,
            "message": record.getMessage(),
        }
        
        # Add extra fields if present
        if hasattr(record, "extra_fields"):
            extra = record.extra_fields
            # Redact sensitive values
            extra = self._redact_sensitive_values(extra)
            log_data.update(extra)
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data)
    
    def _redact_sensitive_values(self, data: dict) -> dict:
        """Recursively redact sensitive values from dictionary."""
        redacted = {}
        for key, value in data.items():
            if any(sensitive in key.lower() for sensitive in self.SENSITIVE_KEYS):
                redacted[key] = "***REDACTED***"
            elif isinstance(value, dict):
                redacted[key] = self._redact_sensitive_values(value)
            else:
                redacted[key] = value
        return redacted


class StructuredLogger:
    """Wrapper for structured logging with context fields."""
    
    def __init__(self, component: str):
        """Initialize logger for a specific component.
        
        Args:
            component: Name of the component (e.g., "email_processor", "intent_classifier")
        """
        self.component = component
        self.logger = logging.getLogger(component)
    
    def _log(self, level: int, message: str, **kwargs: Any) -> None:
        """Internal log method with extra fields."""
        extra_fields = kwargs
        self.logger.log(level, message, extra={"extra_fields": extra_fields})
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message with optional context fields."""
        self._log(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message with optional context fields."""
        self._log(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message with optional context fields."""
        self._log(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message with optional context fields."""
        self._log(logging.ERROR, message, **kwargs)
    
    def critical(self, message: str, **kwargs: Any) -> None:
        """Log critical message with optional context fields."""
        self._log(logging.CRITICAL, message, **kwargs)


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured JSON logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler with JSON formatter
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(console_handler)


def get_logger(component: str) -> StructuredLogger:
    """Get a structured logger for a component.
    
    Args:
        component: Name of the component
        
    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(component)
