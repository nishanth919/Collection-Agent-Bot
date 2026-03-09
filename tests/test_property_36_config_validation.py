"""
Property-based test for configuration validation.

**Validates: Requirements 16.2, 16.3**
Property 36: Required Configuration Validation

For any startup attempt with missing required configuration (database connection, 
Redis connection, email credentials, LLM API keys, Pinecone API keys), the system 
SHALL fail immediately with a descriptive error.
"""
import os
import pytest
from hypothesis import given, strategies as st, settings
from pydantic import ValidationError
from app.config.settings import Settings


# Define required configuration fields
REQUIRED_FIELDS = [
    "database_url",
    "redis_url",
    "imap_host",
    "imap_user",
    "imap_password",
    "smtp_host",
    "smtp_user",
    "smtp_password",
    "gemini_project_id",
    "gemini_api_key",
    "pinecone_api_key",
    "pinecone_environment",
    "pinecone_index_name",
    "collector_email",
]


def create_valid_config() -> dict:
    """Create a valid configuration dictionary."""
    return {
        "database_url": "postgresql://user:pass@localhost:5432/db",
        "redis_url": "redis://localhost:6379/0",
        "imap_host": "imap.example.com",
        "imap_user": "user@example.com",
        "imap_password": "password123",
        "smtp_host": "smtp.example.com",
        "smtp_user": "user@example.com",
        "smtp_password": "password123",
        "gemini_project_id": "project-123",
        "gemini_api_key": "key-123",
        "pinecone_api_key": "pinecone-key-123",
        "pinecone_environment": "us-west1-gcp",
        "pinecone_index_name": "test-index",
        "collector_email": "collector@example.com",
    }


@settings(max_examples=100)
@given(missing_field=st.sampled_from(REQUIRED_FIELDS))
def test_property_36_missing_required_config_fails(missing_field: str):
    """
    Feature: ai-collections-agent, Property 36: Required Configuration Validation
    
    For any startup attempt with missing required configuration, the system SHALL 
    fail immediately with a descriptive error.
    
    This test verifies that when any required configuration field is missing,
    the Settings initialization raises a ValidationError.
    """
    # Arrange: Create config with one required field missing
    config = create_valid_config()
    del config[missing_field]
    
    # Clear environment variables to ensure we're testing from dict
    env_backup = {}
    for key in REQUIRED_FIELDS:
        env_key = key.upper()
        if env_key in os.environ:
            env_backup[env_key] = os.environ[env_key]
            del os.environ[env_key]
    
    try:
        # Act & Assert: Attempt to create Settings should fail
        with pytest.raises(ValidationError) as exc_info:
            Settings(**config)
        
        # Verify the error is descriptive and mentions the missing field
        error_message = str(exc_info.value)
        assert missing_field in error_message.lower() or "field required" in error_message.lower(), \
            f"Error message should mention the missing field '{missing_field}' or indicate a required field is missing"
    
    finally:
        # Restore environment variables
        for key, value in env_backup.items():
            os.environ[key] = value


def test_property_36_all_required_config_present_succeeds():
    """
    Feature: ai-collections-agent, Property 36: Required Configuration Validation
    
    When all required configuration is present, the system SHALL initialize successfully.
    """
    # Arrange: Create complete valid config
    config = create_valid_config()
    
    # Clear environment variables
    env_backup = {}
    for key in REQUIRED_FIELDS:
        env_key = key.upper()
        if env_key in os.environ:
            env_backup[env_key] = os.environ[env_key]
            del os.environ[env_key]
    
    try:
        # Act: Create Settings with all required fields
        settings = Settings(**config)
        
        # Assert: All required fields are accessible
        assert settings.database_url == config["database_url"]
        assert settings.redis_url == config["redis_url"]
        assert settings.imap_host == config["imap_host"]
        assert settings.imap_user == config["imap_user"]
        assert settings.imap_password == config["imap_password"]
        assert settings.smtp_host == config["smtp_host"]
        assert settings.smtp_user == config["smtp_user"]
        assert settings.smtp_password == config["smtp_password"]
        assert settings.gemini_project_id == config["gemini_project_id"]
        assert settings.gemini_api_key == config["gemini_api_key"]
        assert settings.pinecone_api_key == config["pinecone_api_key"]
        assert settings.pinecone_environment == config["pinecone_environment"]
        assert settings.pinecone_index_name == config["pinecone_index_name"]
        assert settings.collector_email == config["collector_email"]
    
    finally:
        # Restore environment variables
        for key, value in env_backup.items():
            os.environ[key] = value


@settings(max_examples=50)
@given(
    missing_fields=st.lists(
        st.sampled_from(REQUIRED_FIELDS),
        min_size=2,
        max_size=5,
        unique=True
    )
)
def test_property_36_multiple_missing_fields_fails(missing_fields: list[str]):
    """
    Feature: ai-collections-agent, Property 36: Required Configuration Validation
    
    For any startup attempt with multiple missing required configuration fields,
    the system SHALL fail immediately with a descriptive error.
    """
    # Arrange: Create config with multiple required fields missing
    config = create_valid_config()
    for field in missing_fields:
        del config[field]
    
    # Clear environment variables
    env_backup = {}
    for key in REQUIRED_FIELDS:
        env_key = key.upper()
        if env_key in os.environ:
            env_backup[env_key] = os.environ[env_key]
            del os.environ[env_key]
    
    try:
        # Act & Assert: Attempt to create Settings should fail
        with pytest.raises(ValidationError) as exc_info:
            Settings(**config)
        
        # Verify the error mentions at least one of the missing fields
        error_message = str(exc_info.value).lower()
        assert any(field in error_message for field in missing_fields) or "field required" in error_message, \
            f"Error message should mention at least one missing field or indicate required fields are missing"
    
    finally:
        # Restore environment variables
        for key, value in env_backup.items():
            os.environ[key] = value


def test_property_36_validate_required_config_function():
    """
    Feature: ai-collections-agent, Property 36: Required Configuration Validation
    
    The validate_required_config() function SHALL fail fast when required 
    configuration is missing.
    """
    from app.config.settings import validate_required_config, _settings
    import app.config.settings as settings_module
    
    # Clear the global settings instance
    settings_module._settings = None
    
    # Clear environment variables to force missing config
    env_backup = {}
    for key in REQUIRED_FIELDS:
        env_key = key.upper()
        if env_key in os.environ:
            env_backup[env_key] = os.environ[env_key]
            del os.environ[env_key]
    
    try:
        # Act & Assert: validate_required_config should raise ValueError
        with pytest.raises(ValueError) as exc_info:
            validate_required_config()
        
        # Verify error message is descriptive
        error_message = str(exc_info.value)
        assert "configuration validation failed" in error_message.lower(), \
            "Error message should indicate configuration validation failed"
    
    finally:
        # Restore environment variables and reset global settings
        for key, value in env_backup.items():
            os.environ[key] = value
        settings_module._settings = None


def test_property_36_descriptive_error_messages():
    """
    Feature: ai-collections-agent, Property 36: Required Configuration Validation
    
    When configuration validation fails, the error message SHALL be descriptive
    and indicate which configuration is missing.
    """
    # Test each required field individually to ensure descriptive errors
    for field in REQUIRED_FIELDS:
        config = create_valid_config()
        del config[field]
        
        # Clear environment variables
        env_backup = {}
        for key in REQUIRED_FIELDS:
            env_key = key.upper()
            if env_key in os.environ:
                env_backup[env_key] = os.environ[env_key]
                del os.environ[env_key]
        
        try:
            with pytest.raises(ValidationError) as exc_info:
                Settings(**config)
            
            # The error should be descriptive
            error_dict = exc_info.value.errors()
            assert len(error_dict) > 0, "ValidationError should contain error details"
            
            # Check that the missing field is identified in the errors
            error_fields = [err.get("loc", []) for err in error_dict]
            field_names = [loc[0] if loc else None for loc in error_fields]
            assert field in field_names, \
                f"Error should identify the missing field '{field}'"
        
        finally:
            # Restore environment variables
            for key, value in env_backup.items():
                os.environ[key] = value
