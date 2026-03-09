# Implementation Plan: AI-Powered Collections Agent

## Overview

This implementation plan breaks down the AI-powered Collections Agent into discrete coding tasks across 10 phases. The system includes 8 core components (Email Processor, Intent Classifier, RAG Engine, Tool Orchestrator, Response Generator, Escalation Manager, Cache Layer, Database Manager), PostgreSQL database with SQLAlchemy ORM, Redis caching, Gemini Vertex LLM integration, Pinecone vector store, and 6 specialized tools. Each task builds incrementally, with property-based tests for the 43 correctness properties and checkpoints for validation.

## Tasks

- [-] 1. Set up project foundation and database layer
  - [x] 1.1 Create project structure with all modules
    - Create directory structure: `app/`, `app/models/`, `app/services/`, `app/api/`, `app/utils/`, `app/config/`, `tests/`
    - Create `__init__.py` files for all modules
    - Set up `requirements.txt` with dependencies: fastapi, sqlalchemy, asyncpg, redis, aioimaplib, google-cloud-aiplatform, pinecone-client, hypothesis, pytest, pytest-asyncio
    - Create `.env.example` with all required configuration variables
    - _Requirements: 16.1, 16.2, 18.1_

  - [x] 1.2 Implement configuration management
    - Create `app/config/settings.py` with Pydantic settings model
    - Load configuration from environment variables
    - Implement validation for required configuration on startup
    - Add configuration profiles for development, staging, production
    - Implement sensitive value redaction for logging
    - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5_

  - [x] 1.3 Write property test for configuration validation
    - **Property 36: Required Configuration Validation**
    - **Validates: Requirements 16.2, 16.3**

  - [x] 1.4 Write property test for sensitive configuration redaction
    - **Property 37: Sensitive Configuration Redaction**
    - **Validates: Requirements 16.5**

  - [x] 1.5 Implement structured logging setup
    - Create `app/utils/logger.py` with JSON structured logging
    - Configure log levels from environment variables
    - Add context fields: timestamp, log level, component name, message
    - Implement log redaction for sensitive values
    - _Requirements: 15.1, 15.2, 15.5_

  - [x] 1.6 Write property test for operation logging completeness
    - **Property 3: Operation Logging Completeness**
    - **Validates: Requirements 1.5, 5.5, 15.1, 15.2, 15.3**

  - [x] 1.7 Define SQLAlchemy database models
    - Create `app/models/customer.py` with Customer model
    - Create `app/models/invoice.py` with Invoice model
    - Create `app/models/payment.py` with Payment model
    - Create `app/models/case.py` with Case model
    - Create `app/models/email_thread.py` with EmailThread model
    - Define all relationships and foreign keys
    - _Requirements: 11.1, 11.2, 11.3, 18.3_

  - [-] 1.8 Implement Database Manager
    - Create `app/services/database_manager.py` with async SQLAlchemy session management
    - Implement connection pooling (min: 5, max: 20 connections)
    - Implement CRUD operations: get_customer, get_invoice, update_payment_promise, create_case, update_case_escalation
    - Add transaction management with automatic rollback on errors
    - Implement deadlock retry logic (up to 5 retries)
    - _Requirements: 11.1, 11.5, 14.4_

  - [x] 1.9 Write property test for foreign key constraint enforcement
    - **Property 25: Foreign Key Constraint Enforcement**
    - **Validates: Requirements 11.3**

  - [x] 1.10 Write property test for transaction rollback on failure
    - **Property 26: Transaction Rollback on Failure**
    - **Validates: Requirements 11.5**

  - [x] 1.11 Write property test for database deadlock retry
    - **Property 33: Database Deadlock Retry**
    - **Validates: Requirements 14.4**

  - [x] 1.12 Set up PostgreSQL with initial schema
    - Create Alembic migration scripts for all tables
    - Create `alembic.ini` configuration
    - Generate initial migration with all models
    - Add indexes on foreign keys and frequently queried fields
    - _Requirements: 11.1, 11.4_

  - [x] 1.13 Create Docker containerization
    - Create `Dockerfile` with Python 3.11+ base image
    - Install all dependencies from requirements.txt
    - Expose port 8000 for FastAPI
    - Create `docker-compose.yml` with app, postgres, and redis services
    - Configure environment variable passing
    - _Requirements: 17.1, 17.2, 17.3, 17.4_

- [-] 2. Checkpoint - Verify foundation setup
  - Ensure all tests pass, verify database migrations work, confirm Docker containers start successfully. Ask the user if questions arise.

- [ ] 3. Implement Email Processor
  - [ ] 3.1 Create Email data models
    - Create `app/models/email.py` with Email and Attachment dataclasses
    - Define fields: id, sender, subject, body, html_body, attachments, received_at, thread_id
    - _Requirements: 1.3, 19.1_

  - [ ] 3.2 Implement IMAP email fetching
    - Create `app/services/email_processor.py` with EmailProcessor class
    - Implement async IMAP connection using aioimaplib
    - Implement fetch_new_emails method with 60-second polling
    - Add connection retry logic with exponential backoff
    - _Requirements: 1.1, 1.2, 1.4_

  - [ ] 3.3 Write property test for retry behavior with exponential backoff
    - **Property 2: Retry Behavior with Exponential Backoff**
    - **Validates: Requirements 1.4, 14.1**

  - [ ] 3.4 Implement email parsing
    - Implement parse_email method for multipart MIME emails
    - Extract sender, subject, body (plain text and HTML), attachments
    - Handle edge cases: empty emails, missing fields, malformed MIME
    - _Requirements: 1.3, 19.1, 19.5_

  - [ ] 3.5 Write property test for email field extraction completeness
    - **Property 1: Email Field Extraction Completeness**
    - **Validates: Requirements 1.3, 19.1**

  - [ ] 3.6 Write property test for multipart MIME handling
    - **Property 40: Multipart MIME Handling**
    - **Validates: Requirements 19.5**

  - [ ] 3.7 Implement email pretty printer
    - Create pretty_print method to format Email objects as readable text
    - Include all fields in formatted output
    - _Requirements: 19.3_

  - [ ] 3.8 Write property test for email round-trip preservation
    - **Property 39: Email Round-Trip Preservation**
    - **Validates: Requirements 19.4**

  - [ ] 3.9 Implement email parsing error handling
    - Add descriptive error messages indicating which field failed to parse
    - Log parsing failures with structured logging
    - Move failed emails to failed queue
    - _Requirements: 19.2_

  - [ ] 3.10 Write property test for email parsing error messages
    - **Property 38: Email Parsing Error Messages**
    - **Validates: Requirements 19.2**

- [ ] 4. Checkpoint - Verify email processing
  - Ensure all tests pass, verify emails can be fetched and parsed. Ask the user if questions arise.

- [ ] 5. Implement LLM integration for Intent Classifier
  - [ ] 5.1 Create Gemini Vertex AI client
    - Create `app/services/llm_client.py` with async Gemini Vertex API integration
    - Implement authentication with API keys
    - Add retry logic for API failures (3 retries with exponential backoff)
    - Implement circuit breaker pattern (5 failures threshold, 60s timeout)
    - _Requirements: 2.1, 14.1_

  - [ ] 5.2 Create IntentResult data model
    - Create `app/models/intent.py` with IntentResult dataclass
    - Define fields: intent, confidence, reasoning, requires_human_review
    - Define intent categories: payment_confirmation, dispute, negotiation, document_request, legal_threat, general_inquiry
    - _Requirements: 2.2_

  - [ ] 5.3 Implement Intent Classifier
    - Create `app/services/intent_classifier.py` with IntentClassifier class
    - Implement classify method with LLM prompt for intent classification
    - Parse LLM JSON response into IntentResult
    - Implement confidence score validation (0.0 to 1.0 range)
    - Set requires_human_review flag when confidence < 0.7
    - Complete classification within 5 seconds
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [ ] 5.4 Write property test for intent classification uniqueness
    - **Property 4: Intent Classification Uniqueness**
    - **Validates: Requirements 2.2**

  - [ ] 5.5 Write property test for confidence score range validation
    - **Property 5: Confidence Score Range Validation**
    - **Validates: Requirements 2.4**

  - [ ] 5.6 Write property test for human review flagging
    - **Property 6: Human Review Flagging**
    - **Validates: Requirements 2.5**

- [ ] 6. Implement RAG Engine with Pinecone
  - [ ] 6.1 Create VectorContext data model
    - Create `app/models/vector_context.py` with VectorContext dataclass
    - Define fields: id, content, document_type, customer_id, relevance_score, metadata
    - _Requirements: 3.2_

  - [ ] 6.2 Implement Pinecone client
    - Create `app/services/pinecone_client.py` with async Pinecone integration
    - Implement connection to Pinecone index
    - Add retry logic for API failures
    - _Requirements: 12.2_

  - [ ] 6.3 Implement text embedding
    - Implement embed_text method using Vertex AI text-embedding-004 model
    - Ensure embedding dimensionality is 768
    - Support batch embedding for efficiency
    - _Requirements: 12.1, 12.5_

  - [ ] 6.4 Write property test for embedding dimensionality consistency
    - **Property 28: Embedding Dimensionality Consistency**
    - **Validates: Requirements 12.5**

  - [ ] 6.5 Write property test for embedding determinism
    - **Property 42: Embedding Determinism**
    - **Validates: Requirements 20.4**

  - [ ] 6.6 Implement vector storage
    - Implement store_embedding method to upsert vectors to Pinecone
    - Include metadata: document_type, customer_id, timestamp, content
    - Support incremental updates
    - _Requirements: 12.2, 12.3, 12.4_

  - [ ] 6.7 Write property test for vector metadata completeness
    - **Property 27: Vector Metadata Completeness**
    - **Validates: Requirements 12.3**

  - [ ] 6.8 Implement RAG Engine
    - Create `app/services/rag_engine.py` with RAGEngine class
    - Implement retrieve_context method to query Pinecone with top_k=5
    - Filter results with relevance score > 0.6
    - Complete retrieval within 2 seconds
    - _Requirements: 3.1, 3.2, 3.4_

  - [ ] 6.9 Write property test for context retrieval count
    - **Property 7: Context Retrieval Count**
    - **Validates: Requirements 3.2**

  - [ ] 6.10 Write property test for relevance score threshold
    - **Property 43: Relevance Score Threshold**
    - **Validates: Requirements 20.5**

  - [ ] 6.11 Write property test for document retrieval round-trip
    - **Property 41: Document Retrieval Round-Trip**
    - **Validates: Requirements 20.2, 20.3**

- [ ] 7. Checkpoint - Verify LLM and RAG integration
  - Ensure all tests pass, verify intent classification and context retrieval work. Ask the user if questions arise.

- [ ] 8. Implement Cache Layer with Redis
  - [ ] 8.1 Implement Redis client
    - Create `app/services/cache_layer.py` with CacheLayer class
    - Implement async Redis connection
    - Add connection retry logic and fallback to database on failure
    - _Requirements: 4.1_

  - [ ] 8.2 Implement cache operations
    - Implement get, set, delete methods
    - Implement get_or_fetch method with cache-aside pattern
    - Set TTL to 3600 seconds (1 hour) for customer data
    - Return cached data within 50ms
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

  - [ ] 8.3 Write property test for cache-first data access
    - **Property 9: Cache-First Data Access**
    - **Validates: Requirements 4.1**

  - [ ] 8.4 Write property test for cache TTL configuration
    - **Property 10: Cache TTL Configuration**
    - **Validates: Requirements 4.3**

  - [ ] 8.5 Write property test for cache population on miss
    - **Property 11: Cache Population on Miss**
    - **Validates: Requirements 4.5**

  - [ ] 8.3 Implement cache invalidation
    - Add cache invalidation on data updates (payment received, promise updated)
    - Implement Redis pub/sub for distributed cache invalidation
    - _Requirements: 4.5_

- [ ] 9. Implement Tool Orchestrator
  - [ ] 9.1 Create ToolExecutionResult data model
    - Create `app/models/tool_execution.py` with ToolExecutionResult dataclass
    - Define fields: tool_name, params, result, success, error, execution_time
    - _Requirements: 5.4_

  - [ ] 9.2 Implement Tool Orchestrator framework
    - Create `app/services/tool_orchestrator.py` with ToolOrchestrator class
    - Implement get_available_tools method
    - Implement invoke_tool method with tool routing
    - Support multi-step tool execution (max 5 tools per email)
    - Log each tool invocation with parameters and results
    - _Requirements: 5.1, 5.3, 5.5_

  - [ ] 9.3 Implement fetch_invoice tool
    - Create tool to retrieve invoice details from database
    - Parameters: customer_id, optional invoice_id
    - Return Invoice object with PDF path
    - _Requirements: 5.1, 6.2, 6.4_

  - [ ] 9.4 Implement fetch_statement tool
    - Create tool to retrieve account statement from database
    - Parameters: customer_id, start_date, end_date
    - Return Statement object with transaction history and PDF path
    - _Requirements: 5.1, 6.3, 6.4_

  - [ ] 9.5 Implement update_payment_promise tool
    - Create tool to record payment promise in database
    - Parameters: invoice_id, promise_date
    - Update invoices table with promise_to_pay_date, promise_updated_at, promise_source="AI agent"
    - Return confirmation of update
    - _Requirements: 5.1, 9.2, 9.3, 9.4_

  - [ ] 9.6 Write property test for payment promise database update
    - **Property 20: Payment Promise Database Update**
    - **Validates: Requirements 9.2, 9.3, 9.4**

  - [ ] 9.7 Implement search_vector_context tool
    - Create tool to query RAG engine
    - Parameters: query, customer_id
    - Return list of VectorContext chunks
    - _Requirements: 5.1_

  - [ ] 9.8 Implement send_email_reply tool
    - Create tool to send email via SMTP
    - Parameters: to, subject, body, attachments
    - Support attachments up to 10 MB
    - Return confirmation of email sent
    - _Requirements: 5.1, 8.3, 8.4_

  - [ ] 9.9 Write property test for attachment size validation
    - **Property 17: Attachment Size Validation**
    - **Validates: Requirements 8.4**

  - [ ] 9.10 Implement escalate_to_collector tool
    - Create tool to escalate case to human collector
    - Parameters: case_id, reason, email_content
    - Update cases table with escalation_flag=true
    - Send notification email to collector
    - Return confirmation of escalation
    - _Requirements: 5.1, 10.3, 10.4_

  - [ ] 9.11 Implement LLM-based tool selection
    - Create prompt for LLM to select tools based on intent and context
    - Parse LLM response to extract tool sequence
    - Pass tool results back to LLM for further reasoning
    - _Requirements: 5.2, 5.4_

  - [ ] 9.12 Write property test for tool result propagation
    - **Property 12: Tool Result Propagation**
    - **Validates: Requirements 5.4**

- [ ] 10. Checkpoint - Verify tool orchestration
  - Ensure all tests pass, verify all 6 tools work correctly. Ask the user if questions arise.

- [ ] 11. Implement Response Generator
  - [ ] 11.1 Create EmailResponse data model
    - Create `app/models/email_response.py` with EmailResponse dataclass
    - Define fields: subject, body, attachments
    - _Requirements: 7.1_

  - [ ] 11.2 Implement Response Generator
    - Create `app/services/response_generator.py` with ResponseGenerator class
    - Implement generate_response method with LLM prompt
    - Include Vector_Context and tool results in prompt
    - Generate professional and empathetic tone
    - Complete generation within 8 seconds
    - _Requirements: 7.1, 7.2, 7.3, 7.4_

  - [ ] 11.3 Write property test for context injection into prompts
    - **Property 8: Context Injection into Prompts**
    - **Validates: Requirements 3.5**

  - [ ] 11.4 Implement response validation
    - Validate no placeholder text (e.g., "[name]", "TODO", "{{variable}}")
    - Validate no incomplete sentences
    - Validate professional tone
    - Validate attachment references match available files
    - _Requirements: 7.5_

  - [ ] 11.5 Write property test for response content validation
    - **Property 15: Response Content Validation**
    - **Validates: Requirements 7.5**

  - [ ] 11.6 Implement document attachment handling
    - Attach invoice and statement PDFs for document requests
    - Verify attachment size does not exceed 10 MB
    - On attachment failure, include download link in email body
    - _Requirements: 8.1, 8.2, 8.4, 8.5_

  - [ ] 11.7 Write property test for document attachment inclusion
    - **Property 16: Document Attachment Inclusion**
    - **Validates: Requirements 8.1, 8.2**

  - [ ] 11.8 Write property test for attachment failure fallback
    - **Property 18: Attachment Failure Fallback**
    - **Validates: Requirements 8.5**

  - [ ] 11.9 Implement payment promise confirmation in response
    - Extract Promise_To_Pay date from negotiation emails
    - Mention committed payment date in generated response
    - _Requirements: 9.1, 9.5_

  - [ ] 11.10 Write property test for promise date extraction
    - **Property 19: Promise Date Extraction**
    - **Validates: Requirements 9.1**

  - [ ] 11.11 Write property test for promise confirmation in response
    - **Property 21: Promise Confirmation in Response**
    - **Validates: Requirements 9.5**

- [ ] 12. Implement Escalation Manager
  - [ ] 12.1 Implement legal keyword scanning
    - Create `app/services/escalation_manager.py` with EscalationManager class
    - Define LEGAL_KEYWORDS list: lawsuit, sue, suing, attorney, lawyer, court, legal action, legal notice, legal counsel, bankruptcy, chapter 7, chapter 11, chapter 13, cease and desist, litigation, judicial
    - Implement scan_for_legal_keywords method (case-insensitive)
    - _Requirements: 10.1_

  - [ ] 12.2 Write property test for legal keyword escalation
    - **Property 22: Legal Keyword Escalation**
    - **Validates: Requirements 10.2**

  - [ ] 12.3 Implement escalation process
    - Set escalation_flag=true in cases table when legal keywords detected
    - Call escalate_to_collector tool with case details
    - Send notification email to human collector within 1 minute
    - Prevent automated response generation when escalated
    - Log escalation with reason and timestamp
    - _Requirements: 10.2, 10.3, 10.4, 10.5_

  - [ ] 12.4 Write property test for escalation tool invocation
    - **Property 23: Escalation Tool Invocation**
    - **Validates: Requirements 10.3**

  - [ ] 12.5 Write property test for automated reply prevention on escalation
    - **Property 24: Automated Reply Prevention on Escalation**
    - **Validates: Requirements 10.5**

  - [ ] 12.6 Implement customer identification from email
    - Extract customer identifier from sender email address
    - Handle cases where customer is not found
    - _Requirements: 6.1_

  - [ ] 12.7 Write property test for customer identification from email
    - **Property 13: Customer Identification from Email**
    - **Validates: Requirements 6.1**

  - [ ] 12.8 Implement document not found error handling
    - Generate error response when requested document does not exist
    - Explain missing document in response
    - _Requirements: 6.5_

  - [ ] 12.9 Write property test for document not found error handling
    - **Property 14: Document Not Found Error Handling**
    - **Validates: Requirements 6.5**

- [ ] 13. Checkpoint - Verify escalation and error handling
  - Ensure all tests pass, verify legal escalation works correctly. Ask the user if questions arise.

- [ ] 14. Implement comprehensive error handling
  - [ ] 14.1 Implement error classification
    - Create `app/utils/error_handler.py` with error classification logic
    - Define retryable errors: network timeouts, rate limiting (429), service unavailability (503), database connection timeouts, Redis failures
    - Define permanent errors: authentication failures (401, 403), invalid request (400), resource not found (404), invalid data, schema validation errors
    - Define critical errors: database corruption, configuration errors, legal escalation, error rate threshold exceeded
    - _Requirements: 14.3_

  - [ ] 14.2 Write property test for error classification
    - **Property 32: Error Classification**
    - **Validates: Requirements 14.3**

  - [ ] 14.2 Implement circuit breaker pattern
    - Implement circuit breaker for external services (LLM API, Pinecone)
    - States: CLOSED (normal), OPEN (too many failures), HALF_OPEN (testing recovery)
    - Configuration: 5 failures threshold, 60s timeout, 2 successes to close
    - _Requirements: 14.1_

  - [ ] 14.3 Implement failed queue management
    - Move emails to failed queue after exhausting retry attempts
    - Create failure log entry for each failed email
    - _Requirements: 14.2_

  - [ ] 14.4 Write property test for failed email queue placement
    - **Property 31: Failed Email Queue Placement**
    - **Validates: Requirements 14.2**

  - [ ] 14.5 Implement error rate monitoring and alerting
    - Track error rate over 10-minute windows
    - Send alert to administrators when error rate exceeds 5%
    - Alert on legal escalation detection (immediate)
    - Alert after 3 consecutive database connection failures
    - Alert after 10 LLM API failures in 5 minutes
    - Alert when failed queue size exceeds 100
    - _Requirements: 14.5_

  - [ ] 14.6 Write property test for error rate alerting
    - **Property 34: Error Rate Alerting**
    - **Validates: Requirements 14.5**

- [ ] 15. Implement asynchronous processing and orchestration
  - [ ] 15.1 Create main orchestration flow
    - Create `app/services/email_orchestrator.py` with async email processing pipeline
    - Orchestrate: fetch email → classify intent → check legal escalation → retrieve context → execute tools → generate response → send email
    - Implement concurrent processing with max 10 concurrent operations
    - Complete end-to-end processing within 15 seconds under normal load
    - _Requirements: 13.1, 13.2, 13.5_

  - [ ] 15.2 Write property test for concurrent processing limit
    - **Property 29: Concurrent Processing Limit**
    - **Validates: Requirements 13.2**

  - [ ] 15.2 Implement failure isolation
    - Ensure one email processing failure does not block other emails
    - Use asyncio task groups for isolation
    - _Requirements: 13.3_

  - [ ] 15.3 Write property test for failure isolation
    - **Property 30: Failure Isolation**
    - **Validates: Requirements 13.3**

  - [ ] 15.3 Implement email processing lifecycle logging
    - Log processing start, processing end, and outcome (success/failure/escalation) for each email
    - _Requirements: 15.4_

  - [ ] 15.4 Write property test for email processing lifecycle logging
    - **Property 35: Email Processing Lifecycle Logging**
    - **Validates: Requirements 15.4**

- [ ] 16. Implement FastAPI application
  - [ ] 16.1 Create FastAPI app with async route handlers
    - Create `app/main.py` with FastAPI application
    - Configure CORS, middleware, exception handlers
    - _Requirements: 13.4_

  - [ ] 16.2 Implement health check endpoint
    - Create GET /health endpoint
    - Return status and timestamp
    - _Requirements: 13.4_

  - [ ] 16.3 Implement manual email processing endpoint
    - Create POST /api/v1/process-email endpoint
    - Accept sender, subject, body in request body
    - Return email_id, intent, confidence, response_sent, escalated, processing_time
    - _Requirements: 13.4_

  - [ ] 16.4 Implement case status endpoint
    - Create GET /api/v1/cases/{case_id} endpoint
    - Return case details: case_id, customer_id, status, escalation_flag, created_at
    - _Requirements: 13.4_

  - [ ] 16.5 Implement manual escalation endpoint
    - Create POST /api/v1/cases/{case_id}/escalate endpoint
    - Accept reason in request body
    - Return case_id, escalated, escalated_at
    - _Requirements: 13.4_

  - [ ] 16.6 Implement admin document embedding endpoint
    - Create POST /api/v1/admin/embed-documents endpoint
    - Accept list of documents with content, document_type, customer_id
    - Return embedded_count, success
    - _Requirements: 12.4_

  - [ ] 16.7 Start background email polling task
    - Create background task to poll IMAP every 60 seconds
    - Use FastAPI lifespan events for startup/shutdown
    - _Requirements: 1.2_

- [ ] 17. Checkpoint - Verify API and orchestration
  - Ensure all tests pass, verify API endpoints work, test end-to-end email flow. Ask the user if questions arise.

- [ ] 18. Implement monitoring and observability
  - [ ] 18.1 Set up Prometheus metrics
    - Create `app/utils/metrics.py` with Prometheus metrics
    - Track: emails_processed_total, email_processing_seconds, concurrent_operations, errors_total, llm_api_calls_total, cache_hits_total, cache_misses_total
    - Expose metrics endpoint at /metrics
    - _Requirements: 15.3_

  - [ ] 18.2 Create monitoring dashboards
    - Document dashboard requirements for real-time email processing status
    - Document error rate trends visualization
    - Document performance metrics (latency percentiles)
    - Document resource utilization tracking
    - _Requirements: 15.3_

  - [ ] 18.3 Configure alert rules
    - Document alert rules for high error rate, legal escalation, database failures, high processing time
    - _Requirements: 14.5_

- [ ] 19. Write comprehensive test suite
  - [ ] 19.1 Write unit tests for Email Processor
    - Test specific email parsing examples (plain text, HTML, multipart)
    - Test edge cases: empty emails, oversized attachments, malformed MIME
    - Target 90% code coverage
    - _Requirements: 1.3, 19.1, 19.5_

  - [ ] 19.2 Write unit tests for Intent Classifier
    - Test with mocked LLM responses
    - Test all intent categories
    - Test confidence threshold edge cases
    - Target 85% code coverage
    - _Requirements: 2.1, 2.2, 2.4, 2.5_

  - [ ] 19.3 Write unit tests for RAG Engine
    - Test with mocked Pinecone responses
    - Test embedding and retrieval
    - Test relevance score filtering
    - Target 85% code coverage
    - _Requirements: 3.1, 3.2, 3.4_

  - [ ] 19.4 Write unit tests for Tool Orchestrator
    - Test each tool individually with mocked dependencies
    - Test tool selection logic
    - Test multi-step execution
    - Target 90% code coverage
    - _Requirements: 5.1, 5.2, 5.3_

  - [ ] 19.5 Write unit tests for Response Generator
    - Test with mocked LLM responses
    - Test response validation
    - Test attachment handling
    - Target 85% code coverage
    - _Requirements: 7.1, 7.5, 8.1, 8.2_

  - [ ] 19.6 Write unit tests for Escalation Manager
    - Test legal keyword detection with specific phrases
    - Test escalation process
    - Test notification sending
    - Target 95% code coverage
    - _Requirements: 10.1, 10.2, 10.3_

  - [ ] 19.7 Write unit tests for Cache Layer
    - Test cache hit/miss scenarios
    - Test TTL expiration
    - Test fallback to database on Redis failure
    - Target 90% code coverage
    - _Requirements: 4.1, 4.3, 4.4, 4.5_

  - [ ] 19.8 Write unit tests for Database Manager
    - Test all CRUD operations
    - Test foreign key constraints
    - Test transaction rollback
    - Test deadlock handling
    - Target 90% code coverage
    - _Requirements: 11.1, 11.3, 11.5, 14.4_

  - [ ] 19.9 Write integration tests for complete email flow
    - Test end-to-end: email fetch → classification → context retrieval → tool execution → response generation → email send
    - Test with real database and Redis (using test containers)
    - Test escalation flow
    - _Requirements: 13.5_

  - [ ] 19.10 Write integration tests for database operations
    - Test all CRUD operations on each table
    - Test foreign key constraints
    - Test concurrent access and deadlock handling
    - Test migration scripts
    - _Requirements: 11.1, 11.3, 11.4, 14.4_

  - [ ] 19.11 Write security tests
    - Test with malicious email content (SQL injection attempts, XSS)
    - Test with oversized attachments
    - Test with malformed MIME structures
    - Test with invalid API keys
    - Test with expired credentials
    - Verify no credentials in logs
    - _Requirements: 16.5_

- [ ] 20. Checkpoint - Verify all tests pass
  - Ensure all unit tests, integration tests, property tests, and security tests pass. Ask the user if questions arise.

- [ ] 21. Performance testing and optimization
  - [ ] 21.1 Run load testing
    - Simulate 100 concurrent emails
    - Verify processing time < 15 seconds per email
    - Verify no more than 10 concurrent operations
    - Monitor database connection pool usage
    - Monitor Redis memory usage
    - _Requirements: 13.2, 13.5_

  - [ ] 21.2 Run stress testing
    - Test with 1000 emails in queue
    - Verify system remains responsive
    - Verify error handling under load
    - Monitor resource usage (CPU, memory, network)
    - _Requirements: 13.3_

  - [ ] 21.3 Optimize bottlenecks
    - Profile code to identify slow operations
    - Optimize database queries
    - Optimize LLM API calls (batching, caching)
    - Optimize vector retrieval
    - _Requirements: 13.5_

- [ ] 22. Create comprehensive documentation
  - [ ] 22.1 Write README with setup instructions
    - Document prerequisites (Python 3.11+, PostgreSQL, Redis, Docker)
    - Document installation steps
    - Document configuration (environment variables)
    - Document running the application
    - Document running tests
    - _Requirements: 17.5_

  - [ ] 22.2 Write API documentation
    - Document all API endpoints with examples
    - Document request/response formats
    - Document error codes and messages
    - _Requirements: 17.5_

  - [ ] 22.3 Write operational runbooks
    - Document deployment procedures
    - Document monitoring and alerting setup
    - Document troubleshooting common issues
    - Document backup and recovery procedures
    - Document scaling considerations
    - _Requirements: 17.5_

  - [ ] 22.4 Document architecture and design decisions
    - Create architecture diagrams
    - Document component interactions
    - Document data flow
    - Document security considerations
    - _Requirements: 18.2_

- [ ] 23. Prepare for production deployment
  - [ ] 23.1 Set up production environment
    - Configure production database (PostgreSQL)
    - Configure production Redis
    - Configure production email accounts (IMAP/SMTP)
    - Configure production LLM API keys (Gemini Vertex)
    - Configure production Pinecone index
    - _Requirements: 16.4_

  - [ ] 23.2 Configure monitoring and alerting
    - Set up Prometheus for metrics collection
    - Set up Grafana dashboards
    - Configure alert rules and notification channels
    - _Requirements: 14.5, 15.3_

  - [ ] 23.3 Run final security review
    - Review all code for security vulnerabilities
    - Verify all secrets are externalized
    - Verify input validation and sanitization
    - Verify authentication and authorization
    - Run security scanning tools
    - _Requirements: 16.5_

  - [ ] 23.4 Deploy to production
    - Build Docker images
    - Deploy containers to production environment
    - Run database migrations
    - Verify all services are running
    - Run smoke tests
    - _Requirements: 17.1, 17.2, 17.3, 17.4_

  - [ ] 23.5 Monitor initial production traffic
    - Monitor email processing rate
    - Monitor error rates
    - Monitor performance metrics
    - Monitor resource utilization
    - Be ready to rollback if issues arise
    - _Requirements: 13.5, 14.5_

- [ ] 24. Final checkpoint - Production readiness
  - Ensure all documentation is complete, all tests pass, production environment is configured, and system is ready for launch. Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional property-based tests and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties (43 total)
- Unit tests validate specific examples and edge cases
- Integration tests validate end-to-end flows
- The implementation follows a 10-phase approach spanning foundation, core components, integration, testing, and deployment
