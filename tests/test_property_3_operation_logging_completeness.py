"""
Property-based test for operation logging completeness.

**Validates: Requirements 1.5, 5.5, 15.1, 15.2, 15.3**
Property 3: Operation Logging Completeness

For any system operation (email retrieval, tool invocation, LLM call), a structured 
JSON log entry SHALL be created containing timestamp, log level, component name, 
and message.
"""
import json
import logging
import io
from datetime import datetime
from typing import Any, Dict
import pytest
from hypothesis import given, strategies as st, settings
from app.utils.logger import JSONFormatter, StructuredLogger, get_logger


# Define operation types that should be logged
OPERATION_TYPES = [
    "email_retrieval",
    "tool_invocation",
    "llm_call",
    "database_operation",
    "cache_operation",
]

# Define valid log levels
LOG_LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

# Define component names
COMPONENT_NAMES = [
    "email_processor",
    "intent_classifier",
    "rag_engine",
    "tool_orchestrator",
    "response_generator",
    "escalation_manager",
    "cache_layer",
    "database_manager",
]


def capture_log_output(logger: StructuredLogger) -> io.StringIO:
    """Helper to capture log output from a logger."""
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.DEBUG)
    return log_stream


def parse_log_entry(log_output: str) -> Dict[str, Any]:
    """Parse a JSON log entry."""
    return json.loads(log_output.strip())


@settings(max_examples=100)
@given(
    component=st.sampled_from(COMPONENT_NAMES),
    operation_type=st.sampled_from(OPERATION_TYPES),
    message=st.text(min_size=10, max_size=100)
)
def test_property_3_log_entry_has_required_fields(
    component: str,
    operation_type: str,
    message: str
):
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    For any system operation, a structured JSON log entry SHALL be created 
    containing timestamp, log level, component name, and message.
    
    This test verifies that all log entries contain the required fields.
    """
    # Arrange: Create a logger for the component
    logger = get_logger(component)
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log an operation
        logger.info(message, operation_type=operation_type)
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Log output is not empty
        assert log_output, "Log output should not be empty"
        
        # Assert: Log is valid JSON
        log_entry = parse_log_entry(log_output)
        
        # Assert: Required fields are present
        assert "timestamp" in log_entry, "Log entry must contain 'timestamp'"
        assert "level" in log_entry, "Log entry must contain 'level'"
        assert "component" in log_entry, "Log entry must contain 'component'"
        assert "message" in log_entry, "Log entry must contain 'message'"
        
        # Assert: Field values are correct
        assert log_entry["component"] == component, \
            f"Component should be '{component}'"
        assert log_entry["message"] == message, \
            f"Message should be '{message}'"
        assert log_entry["level"] == "INFO", \
            "Log level should be 'INFO'"
        
        # Assert: Timestamp is in ISO 8601 format
        timestamp_str = log_entry["timestamp"]
        assert timestamp_str.endswith("Z"), \
            "Timestamp should be in UTC (ending with 'Z')"
        # Verify timestamp can be parsed
        datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


@settings(max_examples=50)
@given(
    component=st.sampled_from(COMPONENT_NAMES),
    log_level=st.sampled_from(LOG_LEVELS),
    message=st.text(min_size=10, max_size=100)
)
def test_property_3_log_entry_at_all_levels(
    component: str,
    log_level: str,
    message: str
):
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    For any system operation at any log level, a structured JSON log entry 
    SHALL be created with all required fields.
    """
    # Arrange: Create a logger for the component
    logger = get_logger(component)
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log at the specified level
        log_method = getattr(logger, log_level.lower())
        log_method(message)
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Log is valid JSON with required fields
        log_entry = parse_log_entry(log_output)
        
        assert "timestamp" in log_entry
        assert "level" in log_entry
        assert "component" in log_entry
        assert "message" in log_entry
        
        # Assert: Log level is correct
        assert log_entry["level"] == log_level, \
            f"Log level should be '{log_level}'"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


@settings(max_examples=50)
@given(
    component=st.sampled_from(COMPONENT_NAMES),
    status=st.sampled_from(["success", "failure", "retry"]),
    email_id=st.text(min_size=5, max_size=20)
)
def test_property_3_email_retrieval_logging(
    component: str,
    status: str,
    email_id: str
):
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    For any email retrieval operation, the log entry SHALL include timestamp 
    and status (Requirement 1.5).
    
    This test verifies that email retrieval operations are logged with 
    timestamp and status.
    """
    # Arrange: Create a logger for email processor
    logger = get_logger(component)
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log an email retrieval operation
        logger.info(
            "Email retrieval operation",
            operation_type="email_retrieval",
            email_id=email_id,
            status=status
        )
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Log is valid JSON
        log_entry = parse_log_entry(log_output)
        
        # Assert: Required fields are present
        assert "timestamp" in log_entry, \
            "Email retrieval log must contain timestamp"
        assert "status" in log_entry, \
            "Email retrieval log must contain status"
        
        # Assert: Status value is correct
        assert log_entry["status"] == status, \
            f"Status should be '{status}'"
        
        # Assert: Email ID is logged
        assert log_entry["email_id"] == email_id, \
            f"Email ID should be '{email_id}'"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


@settings(max_examples=50)
@given(
    tool_name=st.sampled_from([
        "fetch_invoice",
        "fetch_statement",
        "update_payment_promise",
        "search_vector_context",
        "send_email_reply",
        "escalate_to_collector"
    ]),
    params=st.dictionaries(
        keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Lu", "Ll"))),
        values=st.one_of(st.text(max_size=50), st.integers(), st.booleans()),
        min_size=1,
        max_size=3
    ),
    result=st.text(min_size=5, max_size=50)
)
def test_property_3_tool_invocation_logging(
    tool_name: str,
    params: Dict[str, Any],
    result: str
):
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    For any tool invocation, the log entry SHALL include parameters and results 
    (Requirement 5.5).
    
    This test verifies that tool invocations are logged with parameters and results.
    """
    # Arrange: Create a logger for tool orchestrator
    logger = get_logger("tool_orchestrator")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log a tool invocation
        logger.info(
            "Tool invocation",
            operation_type="tool_invocation",
            tool_name=tool_name,
            params=params,
            result=result
        )
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Log is valid JSON
        log_entry = parse_log_entry(log_output)
        
        # Assert: Required fields are present
        assert "tool_name" in log_entry, \
            "Tool invocation log must contain tool_name"
        assert "params" in log_entry, \
            "Tool invocation log must contain params"
        assert "result" in log_entry, \
            "Tool invocation log must contain result"
        
        # Assert: Values are correct
        assert log_entry["tool_name"] == tool_name, \
            f"Tool name should be '{tool_name}'"
        assert log_entry["params"] == params, \
            "Parameters should match"
        assert log_entry["result"] == result, \
            f"Result should be '{result}'"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


@settings(max_examples=50)
@given(
    prompt=st.text(min_size=20, max_size=200),
    response=st.text(min_size=20, max_size=200),
    model=st.sampled_from(["gemini-1.5-flash", "gemini-1.5-pro"])
)
def test_property_3_llm_call_logging(
    prompt: str,
    response: str,
    model: str
):
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    For any LLM call, the log entry SHALL include prompts and responses 
    (Requirement 15.3).
    
    This test verifies that LLM calls are logged with prompts and responses.
    """
    # Arrange: Create a logger for intent classifier or response generator
    logger = get_logger("intent_classifier")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log an LLM call
        logger.info(
            "LLM API call",
            operation_type="llm_call",
            model=model,
            prompt=prompt,
            response=response
        )
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Log is valid JSON
        log_entry = parse_log_entry(log_output)
        
        # Assert: Required fields are present
        assert "prompt" in log_entry, \
            "LLM call log must contain prompt"
        assert "response" in log_entry, \
            "LLM call log must contain response"
        assert "model" in log_entry, \
            "LLM call log must contain model"
        
        # Assert: Values are correct
        assert log_entry["prompt"] == prompt, \
            "Prompt should match"
        assert log_entry["response"] == response, \
            "Response should match"
        assert log_entry["model"] == model, \
            f"Model should be '{model}'"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


def test_property_3_structured_json_format():
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    All operations SHALL be logged in structured JSON format (Requirement 15.1).
    
    This test verifies that log entries are valid JSON and properly structured.
    """
    # Arrange: Create a logger
    logger = get_logger("test_component")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log multiple operations
        logger.info("Operation 1", operation_type="email_retrieval", status="success")
        logger.info("Operation 2", operation_type="tool_invocation", tool_name="fetch_invoice")
        logger.info("Operation 3", operation_type="llm_call", model="gemini-1.5-flash")
        
        # Get the log output
        log_output = log_stream.getvalue()
        
        # Assert: Each line is valid JSON
        log_lines = log_output.strip().split("\n")
        assert len(log_lines) == 3, "Should have 3 log entries"
        
        for line in log_lines:
            # Should be valid JSON
            log_entry = json.loads(line)
            
            # Should have required fields
            assert "timestamp" in log_entry
            assert "level" in log_entry
            assert "component" in log_entry
            assert "message" in log_entry
            
            # Should be properly structured
            assert isinstance(log_entry, dict)
            assert isinstance(log_entry["timestamp"], str)
            assert isinstance(log_entry["level"], str)
            assert isinstance(log_entry["component"], str)
            assert isinstance(log_entry["message"], str)
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


def test_property_3_timestamp_format():
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    Each log entry SHALL include a timestamp in ISO 8601 format (Requirement 15.2).
    
    This test verifies that timestamps are properly formatted.
    """
    # Arrange: Create a logger
    logger = get_logger("test_component")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log an operation
        before_time = datetime.utcnow()
        logger.info("Test operation")
        after_time = datetime.utcnow()
        
        # Get the log output
        log_output = log_stream.getvalue()
        log_entry = parse_log_entry(log_output)
        
        # Assert: Timestamp is present and in correct format
        assert "timestamp" in log_entry
        timestamp_str = log_entry["timestamp"]
        
        # Should end with 'Z' for UTC
        assert timestamp_str.endswith("Z"), \
            "Timestamp should be in UTC (ending with 'Z')"
        
        # Should be parseable as ISO 8601
        timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        
        # Should be within reasonable time range
        assert before_time <= timestamp.replace(tzinfo=None) <= after_time, \
            "Timestamp should be within the operation time range"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


@settings(max_examples=50)
@given(
    extra_fields=st.dictionaries(
        keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Lu", "Ll"))),
        values=st.one_of(st.text(max_size=50), st.integers(), st.booleans()),
        min_size=1,
        max_size=5
    )
)
def test_property_3_additional_context_fields(extra_fields: Dict[str, Any]):
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    Log entries MAY include additional context fields beyond the required fields.
    
    This test verifies that additional context fields are properly included in logs.
    """
    # Arrange: Create a logger
    logger = get_logger("test_component")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log with additional context fields
        logger.info("Test operation", **extra_fields)
        
        # Get the log output
        log_output = log_stream.getvalue()
        log_entry = parse_log_entry(log_output)
        
        # Assert: Required fields are present
        assert "timestamp" in log_entry
        assert "level" in log_entry
        assert "component" in log_entry
        assert "message" in log_entry
        
        # Assert: Additional fields are present
        for key, value in extra_fields.items():
            assert key in log_entry, \
                f"Additional field '{key}' should be present in log"
            assert log_entry[key] == value, \
                f"Additional field '{key}' should have correct value"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


def test_property_3_multiple_operations_logged_independently():
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    Multiple operations SHALL be logged independently, each with their own 
    complete log entry.
    
    This test verifies that multiple operations create separate log entries.
    """
    # Arrange: Create a logger
    logger = get_logger("test_component")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log multiple different operations
        logger.info("Email retrieval", operation_type="email_retrieval", status="success")
        logger.info("Tool invocation", operation_type="tool_invocation", tool_name="fetch_invoice")
        logger.info("LLM call", operation_type="llm_call", model="gemini-1.5-flash")
        
        # Get the log output
        log_output = log_stream.getvalue()
        log_lines = log_output.strip().split("\n")
        
        # Assert: Should have 3 separate log entries
        assert len(log_lines) == 3, "Should have 3 independent log entries"
        
        # Assert: Each entry is complete and independent
        log_entries = [parse_log_entry(line) for line in log_lines]
        
        # First entry - email retrieval
        assert log_entries[0]["operation_type"] == "email_retrieval"
        assert log_entries[0]["status"] == "success"
        assert "timestamp" in log_entries[0]
        
        # Second entry - tool invocation
        assert log_entries[1]["operation_type"] == "tool_invocation"
        assert log_entries[1]["tool_name"] == "fetch_invoice"
        assert "timestamp" in log_entries[1]
        
        # Third entry - LLM call
        assert log_entries[2]["operation_type"] == "llm_call"
        assert log_entries[2]["model"] == "gemini-1.5-flash"
        assert "timestamp" in log_entries[2]
        
        # Assert: Each has unique timestamp
        timestamps = [entry["timestamp"] for entry in log_entries]
        # Timestamps should be in chronological order or equal
        for i in range(len(timestamps) - 1):
            assert timestamps[i] <= timestamps[i + 1], \
                "Timestamps should be in chronological order"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


def test_property_3_exception_logging_includes_required_fields():
    """
    Feature: ai-collections-agent, Property 3: Operation Logging Completeness
    
    When logging exceptions, the log entry SHALL still include all required 
    fields (timestamp, level, component, message).
    
    This test verifies that exception logs are complete.
    """
    # Arrange: Create a logger
    logger = get_logger("test_component")
    log_stream = capture_log_output(logger)
    
    try:
        # Act: Log an error with exception context
        try:
            raise ValueError("Test exception")
        except ValueError:
            logger.error(
                "Operation failed",
                operation_type="email_retrieval",
                status="failure"
            )
        
        # Get the log output
        log_output = log_stream.getvalue()
        log_entry = parse_log_entry(log_output)
        
        # Assert: Required fields are present
        assert "timestamp" in log_entry
        assert "level" in log_entry
        assert "component" in log_entry
        assert "message" in log_entry
        
        # Assert: Log level is ERROR
        assert log_entry["level"] == "ERROR"
        
        # Assert: Operation context is preserved
        assert log_entry["operation_type"] == "email_retrieval"
        assert log_entry["status"] == "failure"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()
