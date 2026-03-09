"""
Property-based test for sensitive configuration redaction.

**Validates: Requirements 16.5**
Property 37: Sensitive Configuration Redaction

For any log entry, sensitive configuration values (passwords, API keys, tokens) 
SHALL not appear in the log output.
"""
import json
import logging
import pytest
from hypothesis import given, strategies as st, settings
from app.utils.logger import JSONFormatter, StructuredLogger, setup_logging
from app.config.settings import Settings


# Define sensitive field names that should be redacted
SENSITIVE_FIELDS = [
    "password",
    "api_key",
    "token",
    "secret",
    "credential",
    "imap_password",
    "smtp_password",
    "gemini_api_key",
    "pinecone_api_key",
]


def create_valid_config() -> dict:
    """Create a valid configuration dictionary with sensitive values."""
    return {
        "database_url": "postgresql://user:pass@localhost:5432/db",
        "redis_url": "redis://localhost:6379/0",
        "imap_host": "imap.example.com",
        "imap_user": "user@example.com",
        "imap_password": "secret_password_123",
        "smtp_host": "smtp.example.com",
        "smtp_user": "user@example.com",
        "smtp_password": "secret_smtp_pass",
        "gemini_project_id": "project-123",
        "gemini_api_key": "secret_gemini_key_456",
        "pinecone_api_key": "secret_pinecone_key_789",
        "pinecone_environment": "us-west1-gcp",
        "pinecone_index_name": "test-index",
        "collector_email": "collector@example.com",
    }


@settings(max_examples=100)
@given(
    sensitive_value=st.text(min_size=8, max_size=50),
    sensitive_key=st.sampled_from(SENSITIVE_FIELDS)
)
def test_property_37_sensitive_values_redacted_in_logs(sensitive_value: str, sensitive_key: str):
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    For any log entry containing sensitive configuration values, those values 
    SHALL be redacted and not appear in the log output.
    
    This test verifies that when logging data with sensitive keys, the values
    are replaced with a redaction marker.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    # Create a test handler to capture log output
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.INFO)
    
    try:
        # Act: Log a message with sensitive data
        logger.info("Test message", **{sensitive_key: sensitive_value})
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: The sensitive value should NOT appear in the log
        assert sensitive_value not in log_output, \
            f"Sensitive value '{sensitive_value}' should not appear in log output"
        
        # Assert: The redaction marker should appear instead
        assert "***REDACTED***" in log_output, \
            "Log output should contain redaction marker"
        
        # Assert: The log is valid JSON
        log_json = json.loads(log_output.strip())
        
        # Assert: The sensitive key exists but with redacted value
        assert sensitive_key in log_json, \
            f"Sensitive key '{sensitive_key}' should be present in log"
        assert log_json[sensitive_key] == "***REDACTED***", \
            f"Value for '{sensitive_key}' should be redacted"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)


@settings(max_examples=50)
@given(
    sensitive_data=st.dictionaries(
        keys=st.sampled_from(SENSITIVE_FIELDS),
        values=st.text(min_size=8, max_size=50),
        min_size=1,
        max_size=5
    )
)
def test_property_37_multiple_sensitive_values_redacted(sensitive_data: dict):
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    For any log entry containing multiple sensitive configuration values, 
    all sensitive values SHALL be redacted.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.INFO)
    
    try:
        # Act: Log a message with multiple sensitive fields
        logger.info("Test message with multiple sensitive fields", **sensitive_data)
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: None of the sensitive values should appear in the log
        for key, value in sensitive_data.items():
            assert value not in log_output, \
                f"Sensitive value for '{key}' should not appear in log output"
        
        # Assert: The log is valid JSON
        log_json = json.loads(log_output.strip())
        
        # Assert: All sensitive keys exist but with redacted values
        for key in sensitive_data.keys():
            assert key in log_json, \
                f"Sensitive key '{key}' should be present in log"
            assert log_json[key] == "***REDACTED***", \
                f"Value for '{key}' should be redacted"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)


@settings(max_examples=50)
@given(
    non_sensitive_key=st.text(
        min_size=1, 
        max_size=20,
        alphabet=st.characters(whitelist_categories=("Lu", "Ll"))
    ).filter(lambda x: not any(s in x.lower() for s in SENSITIVE_FIELDS)),
    non_sensitive_value=st.text(min_size=1, max_size=50)
)
def test_property_37_non_sensitive_values_not_redacted(non_sensitive_key: str, non_sensitive_value: str):
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    For any log entry containing non-sensitive configuration values, those values 
    SHALL NOT be redacted and should appear normally in the log output.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.INFO)
    
    try:
        # Act: Log a message with non-sensitive data
        logger.info("Test message", **{non_sensitive_key: non_sensitive_value})
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: The log is valid JSON
        log_json = json.loads(log_output.strip())
        
        # Assert: The non-sensitive value should appear as-is
        assert non_sensitive_key in log_json, \
            f"Non-sensitive key '{non_sensitive_key}' should be present in log"
        assert log_json[non_sensitive_key] == non_sensitive_value, \
            f"Non-sensitive value should not be redacted"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)


def test_property_37_nested_sensitive_values_redacted():
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    For any log entry containing nested dictionaries with sensitive values,
    those values SHALL be redacted at any nesting level.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.INFO)
    
    try:
        # Act: Log a message with nested sensitive data
        # Use "auth_info" instead of "credentials" to avoid key-level redaction
        config_data = {
            "api_key": "secret_key_123",
            "host": "example.com",
            "auth_info": {
                "password": "secret_pass_456",
                "username": "test_user"
            }
        }
        logger.info("Test message with nested data", config=config_data)
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Sensitive values should not appear
        assert "secret_key_123" not in log_output, \
            "Nested sensitive value 'secret_key_123' should not appear in log"
        assert "secret_pass_456" not in log_output, \
            "Deeply nested sensitive value 'secret_pass_456' should not appear in log"
        
        # Assert: Non-sensitive values should appear
        assert "example.com" in log_output, \
            "Non-sensitive value 'example.com' should appear in log"
        assert "test_user" in log_output, \
            "Non-sensitive username should appear in log"
        
        # Assert: The log is valid JSON
        log_json = json.loads(log_output.strip())
        
        # Assert: Nested structure is preserved with redacted values
        assert "config" in log_json
        assert isinstance(log_json["config"], dict), \
            "Config should be a dictionary"
        assert log_json["config"]["api_key"] == "***REDACTED***", \
            "Nested api_key should be redacted"
        assert log_json["config"]["host"] == "example.com", \
            "Non-sensitive host should not be redacted"
        assert isinstance(log_json["config"]["auth_info"], dict), \
            "Auth info should be a dictionary"
        assert log_json["config"]["auth_info"]["password"] == "***REDACTED***", \
            "Deeply nested password should be redacted"
        assert log_json["config"]["auth_info"]["username"] == "test_user", \
            "Non-sensitive username should not be redacted"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)


def test_property_37_settings_get_safe_dict_redacts_sensitive_values():
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    The Settings.get_safe_dict() method SHALL return configuration with all
    sensitive values redacted.
    """
    # Arrange: Create settings with sensitive values
    config = create_valid_config()
    settings = Settings(**config)
    
    # Act: Get safe dictionary representation
    safe_dict = settings.get_safe_dict()
    
    # Assert: Sensitive values are redacted
    assert safe_dict["imap_password"] == "***REDACTED***", \
        "IMAP password should be redacted"
    assert safe_dict["smtp_password"] == "***REDACTED***", \
        "SMTP password should be redacted"
    assert safe_dict["gemini_api_key"] == "***REDACTED***", \
        "Gemini API key should be redacted"
    assert safe_dict["pinecone_api_key"] == "***REDACTED***", \
        "Pinecone API key should be redacted"
    assert safe_dict["database_url"] == "***REDACTED***", \
        "Database URL should be redacted (may contain password)"
    assert safe_dict["redis_url"] == "***REDACTED***", \
        "Redis URL should be redacted (may contain password)"
    
    # Assert: Non-sensitive values are not redacted
    assert safe_dict["imap_host"] == config["imap_host"], \
        "Non-sensitive IMAP host should not be redacted"
    assert safe_dict["gemini_project_id"] == config["gemini_project_id"], \
        "Non-sensitive project ID should not be redacted"
    
    # Assert: Original sensitive values do not appear
    assert config["imap_password"] not in str(safe_dict), \
        "Original IMAP password should not appear in safe dict"
    assert config["smtp_password"] not in str(safe_dict), \
        "Original SMTP password should not appear in safe dict"
    assert config["gemini_api_key"] not in str(safe_dict), \
        "Original Gemini API key should not appear in safe dict"


@settings(max_examples=50)
@given(
    log_level=st.sampled_from(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]),
    sensitive_key=st.sampled_from(SENSITIVE_FIELDS),
    sensitive_value=st.text(min_size=8, max_size=50)
)
def test_property_37_redaction_works_at_all_log_levels(
    log_level: str, 
    sensitive_key: str, 
    sensitive_value: str
):
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    For any log entry at any log level (DEBUG, INFO, WARNING, ERROR, CRITICAL),
    sensitive values SHALL be redacted.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.DEBUG)  # Set to DEBUG to capture all levels
    
    try:
        # Act: Log at the specified level with sensitive data
        log_method = getattr(logger, log_level.lower())
        log_method("Test message", **{sensitive_key: sensitive_value})
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: The sensitive value should NOT appear in the log
        assert sensitive_value not in log_output, \
            f"Sensitive value should not appear in {log_level} log"
        
        # Assert: The redaction marker should appear
        assert "***REDACTED***" in log_output, \
            f"Redaction marker should appear in {log_level} log"
        
        # Assert: The log level is correct
        log_json = json.loads(log_output.strip())
        assert log_json["level"] == log_level, \
            f"Log level should be {log_level}"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)


def test_property_37_case_insensitive_sensitive_key_detection():
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    Sensitive key detection SHALL be case-insensitive, so keys like "Password",
    "API_KEY", "Token" are all recognized as sensitive.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.INFO)
    
    try:
        # Test various case variations
        test_cases = [
            ("Password", "secret123"),
            ("API_KEY", "key456"),
            ("Token", "token789"),
            ("SECRET", "secret_value"),
            ("my_password", "pass123"),
            ("user_api_key", "apikey456"),
        ]
        
        for key, value in test_cases:
            log_stream.truncate(0)
            log_stream.seek(0)
            
            # Act: Log with case-varied sensitive key
            logger.info("Test message", **{key: value})
            
            # Get the log output
            log_output = log_stream.getvalue()
            
            # Assert: The sensitive value should be redacted
            assert value not in log_output, \
                f"Sensitive value for key '{key}' should not appear in log"
            assert "***REDACTED***" in log_output, \
                f"Redaction marker should appear for key '{key}'"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)


def test_property_37_exception_logging_does_not_leak_sensitive_data():
    """
    Feature: ai-collections-agent, Property 37: Sensitive Configuration Redaction
    
    When logging exceptions, sensitive values in the exception context SHALL
    be redacted and not appear in the log output.
    """
    # Arrange: Create a logger with JSON formatter
    logger = StructuredLogger("test_component")
    
    import io
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.ERROR)
    
    try:
        # Act: Log an error with sensitive data in context
        sensitive_password = "super_secret_password_123"
        try:
            # Simulate an error with sensitive data in context
            raise ValueError("Authentication failed")
        except ValueError:
            logger.error(
                "Error occurred during authentication",
                password=sensitive_password,
                user="test_user"
            )
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: The sensitive password should not appear
        assert sensitive_password not in log_output, \
            "Sensitive password should not appear in error log"
        
        # Assert: The redaction marker should appear
        assert "***REDACTED***" in log_output, \
            "Redaction marker should appear in error log"
        
        # Assert: Non-sensitive data should appear
        assert "test_user" in log_output, \
            "Non-sensitive user field should appear in log"
    
    finally:
        # Cleanup
        logger.logger.removeHandler(handler)
