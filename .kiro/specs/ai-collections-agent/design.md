# Design Document: AI-Powered Collections Agent

## Overview

The AI-powered Collections Agent is an intelligent email automation system that autonomously processes customer communications related to outstanding invoices and payments. The system leverages Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), and tool-based agent orchestration to understand customer intent, retrieve relevant context, and generate appropriate responses.

### Core Capabilities

- Automated email ingestion via IMAP/Gmail API
- LLM-based intent classification using Gemini Vertex
- Context retrieval using RAG with Pinecone vector store
- Tool-based agent orchestration with 6 specialized tools
- Autonomous response generation with legal escalation detection
- Asynchronous processing with Redis caching and PostgreSQL persistence

### Technology Stack

- **Backend Framework**: FastAPI (async Python web framework)
- **LLM Provider**: Google Gemini Vertex AI
- **Vector Store**: Pinecone
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Cache**: Redis
- **Email**: IMAP/Gmail API for ingestion, SMTP for sending
- **Containerization**: Docker
- **Language**: Python 3.11+

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Email Layer"
        IMAP[IMAP/Gmail API]
        SMTP[SMTP Server]
    end
    
    subgraph "API Layer"
        API[FastAPI Application]
    end
    
    subgraph "Processing Layer"
        EP[Email Processor]
        IC[Intent Classifier]
        TO[Tool Orchestrator]
        RG[Response Generator]
        EM[Escalation Manager]
    end
    
    subgraph "Intelligence Layer"
        LLM[Gemini Vertex LLM]
        RAG[RAG Engine]
    end
    
    subgraph "Data Layer"
        Cache[Redis Cache]
        DB[(PostgreSQL)]
        Vector[(Pinecone Vector Store)]
    end
    
    IMAP -->|Fetch Emails| EP
    EP -->|Parse & Extract| IC
    IC -->|Classify Intent| LLM
    IC -->|Check Legal Keywords| EM
    EM -->|Escalate if Needed| TO
    IC -->|Normal Flow| TO
    TO -->|Retrieve Context| RAG
    RAG -->|Query Vectors| Vector
    RAG -->|Embed Text| LLM
    TO -->|Execute Tools| DB
    TO -->|Check Cache| Cache
    Cache -->|Cache Miss| DB
    TO -->|Generate Response| RG
    RG -->|Create Reply| LLM
    RG -->|Send Email| SMTP
    
    API -->|Orchestrate| EP
```

### Component Interaction Flow

1. **Email Ingestion**: Email Processor polls IMAP/Gmail API every 60 seconds
2. **Intent Classification**: Intent Classifier sends email to Gemini Vertex for categorization
3. **Legal Check**: Escalation Manager scans for legal keywords before processing
4. **Context Retrieval**: RAG Engine queries Pinecone for relevant customer history
5. **Tool Execution**: Tool Orchestrator selects and executes appropriate tools based on intent
6. **Response Generation**: Response Generator creates reply using LLM with retrieved context
7. **Email Delivery**: System sends response via SMTP with attachments if needed

### Asynchronous Processing Model

The system uses Python's `asyncio` for non-blocking I/O operations:

```python
# Conceptual async flow
async def process_email(email):
    intent = await classify_intent(email)
    if await check_legal_escalation(email):
        await escalate_to_human(email)
        return
    
    context = await retrieve_context(email)
    tools_result = await execute_tools(intent, context)
    response = await generate_response(intent, context, tools_result)
    await send_email(response)
```

Maximum concurrent operations: 10 emails processed simultaneously.

## Components and Interfaces

### 1. Email Processor

**Responsibility**: Ingest emails from IMAP/Gmail API and parse into structured format.

**Interface**:
```python
class EmailProcessor:
    async def fetch_new_emails(self) -> List[Email]
    async def parse_email(self, raw_email: bytes) -> Email
    def extract_sender(self, email: Email) -> str
    def extract_subject(self, email: Email) -> str
    def extract_body(self, email: Email) -> str
    def extract_attachments(self, email: Email) -> List[Attachment]
```

**Implementation Details**:
- Uses `aioimaplib` for async IMAP connections or Google API client for Gmail
- Retry logic: 3 attempts with exponential backoff (1s, 2s, 4s)
- Polling interval: 60 seconds
- Handles multipart MIME emails (plain text and HTML)
- Logs all operations with structured JSON logging

**Error Handling**:
- Connection failures: retry with backoff
- Parse failures: log error and move to failed queue
- Authentication failures: alert administrator immediately

### 2. Intent Classifier

**Responsibility**: Classify customer email intent using Gemini Vertex LLM.

**Interface**:
```python
class IntentClassifier:
    async def classify(self, email: Email) -> IntentResult
    def get_confidence_score(self, result: IntentResult) -> float
    def requires_human_review(self, result: IntentResult) -> bool
```

**Intent Categories**:
- `payment_confirmation`: Customer confirming payment made
- `dispute`: Customer disputing invoice or charges
- `negotiation`: Customer requesting payment plan or extension
- `document_request`: Customer requesting invoice or statement
- `legal_threat`: Customer mentioning legal action
- `general_inquiry`: Other customer questions

**LLM Prompt Structure**:
```
You are an intent classifier for a collections agent. Analyze the following email and classify it into exactly one category.

Email:
From: {sender}
Subject: {subject}
Body: {body}

Categories: payment_confirmation, dispute, negotiation, document_request, legal_threat, general_inquiry

Respond in JSON format:
{
  "intent": "<category>",
  "confidence": <0.0-1.0>,
  "reasoning": "<brief explanation>"
}
```

**Performance Requirements**:
- Classification time: < 5 seconds
- Confidence threshold: 0.7 (below triggers human review)

### 3. RAG Engine

**Responsibility**: Retrieve relevant context from Pinecone vector store using semantic search.

**Interface**:
```python
class RAGEngine:
    async def embed_text(self, text: str) -> List[float]
    async def store_embedding(self, text: str, metadata: dict) -> str
    async def retrieve_context(self, query: str, top_k: int = 5) -> List[VectorContext]
    async def update_embeddings(self, documents: List[Document]) -> None
```

**Vector Store Schema**:
```python
{
    "id": "unique_doc_id",
    "values": [0.123, 0.456, ...],  # embedding vector
    "metadata": {
        "document_type": "invoice_note|contract_term|payment_history",
        "customer_id": "cust_123",
        "timestamp": "2024-01-15T10:30:00Z",
        "content": "original text snippet"
    }
}
```

**Embedding Model**: 
- Use `text-embedding-004` from Google Vertex AI
- Dimensionality: 768
- Batch embedding for efficiency

**Retrieval Process**:
1. Embed incoming email text
2. Query Pinecone with embedding vector
3. Retrieve top 5 most similar documents
4. Filter results with relevance score > 0.6
5. Inject context into LLM prompt

**Performance Requirements**:
- Retrieval time: < 2 seconds
- Top-k results: 5 documents

### 4. Tool Orchestrator

**Responsibility**: Select and execute appropriate tools based on LLM reasoning.

**Interface**:
```python
class ToolOrchestrator:
    async def execute_tool_sequence(self, intent: IntentResult, context: List[VectorContext]) -> ToolExecutionResult
    def get_available_tools(self) -> List[Tool]
    async def invoke_tool(self, tool_name: str, params: dict) -> Any
```

**Available Tools**:

1. **fetch_invoice**
   - Parameters: `customer_id: str, invoice_id: Optional[str]`
   - Returns: Invoice object with details and PDF path
   
2. **fetch_statement**
   - Parameters: `customer_id: str, start_date: date, end_date: date`
   - Returns: Statement object with transaction history and PDF path

3. **update_payment_promise**
   - Parameters: `invoice_id: str, promise_date: date`
   - Returns: Confirmation of update

4. **search_vector_context**
   - Parameters: `query: str, customer_id: str`
   - Returns: List of relevant context chunks

5. **send_email_reply**
   - Parameters: `to: str, subject: str, body: str, attachments: List[str]`
   - Returns: Confirmation of email sent

6. **escalate_to_collector**
   - Parameters: `case_id: str, reason: str, email_content: str`
   - Returns: Confirmation of escalation

**Tool Selection Logic**:
The LLM receives a tool description and selects tools based on the customer intent:

```
Available tools:
- fetch_invoice: Retrieve invoice details for a customer
- fetch_statement: Retrieve account statement for a customer
- update_payment_promise: Record a customer's promise to pay by a specific date
- search_vector_context: Search for relevant customer history
- send_email_reply: Send an email response to the customer
- escalate_to_collector: Escalate case to human collector

Customer email intent: {intent}
Customer email: {email_body}
Retrieved context: {vector_context}

What tools should be executed and in what order? Respond in JSON:
{
  "tools": [
    {"name": "tool_name", "params": {...}},
    ...
  ],
  "reasoning": "explanation"
}
```

**Multi-Step Execution**:
- Tools execute sequentially
- Results from previous tools feed into subsequent tool parameters
- Maximum 5 tools per email processing

### 5. Response Generator

**Responsibility**: Generate professional email responses using LLM.

**Interface**:
```python
class ResponseGenerator:
    async def generate_response(self, intent: IntentResult, context: List[VectorContext], tool_results: dict) -> EmailResponse
    def validate_response(self, response: EmailResponse) -> bool
    def format_response(self, response: EmailResponse) -> str
```

**LLM Prompt Structure**:
```
You are a professional collections agent responding to a customer email. Generate a response that is empathetic, professional, and addresses the customer's needs.

Customer Email:
From: {sender}
Subject: {subject}
Body: {body}

Intent: {intent}
Confidence: {confidence}

Retrieved Context:
{vector_context}

Tool Execution Results:
{tool_results}

Generate an email response that:
1. Addresses the customer's specific request
2. Maintains a professional and empathetic tone
3. Includes relevant information from context and tool results
4. Provides clear next steps if applicable
5. Is complete with no placeholder text

Response format:
{
  "subject": "Re: {original_subject}",
  "body": "<email body>",
  "attachments": ["invoice.pdf", ...]
}
```

**Response Validation**:
- Check for placeholder text (e.g., "[customer name]", "TODO")
- Verify no incomplete sentences
- Ensure professional tone (no informal language)
- Validate attachment references match available files

**Performance Requirements**:
- Generation time: < 8 seconds
- Tone: Professional and empathetic

### 6. Escalation Manager

**Responsibility**: Detect legal threats and escalate cases to human collectors.

**Interface**:
```python
class EscalationManager:
    def scan_for_legal_keywords(self, email: Email) -> bool
    async def escalate_case(self, case_id: str, email: Email) -> None
    async def notify_collector(self, case_id: str, reason: str) -> None
```

**Legal Keywords**:
```python
LEGAL_KEYWORDS = [
    "lawsuit", "sue", "suing", "attorney", "lawyer",
    "court", "legal action", "legal notice", "legal counsel",
    "bankruptcy", "chapter 7", "chapter 11", "chapter 13",
    "cease and desist", "litigation", "judicial"
]
```

**Escalation Process**:
1. Scan email body for legal keywords (case-insensitive)
2. If detected, set `escalation_flag = true` in cases table
3. Call `escalate_to_collector` tool with case details
4. Send notification email to human collector within 1 minute
5. Prevent automated response generation
6. Log escalation with reason and timestamp

**Notification Email Template**:
```
Subject: URGENT: Legal Escalation - Case #{case_id}

A customer email has been flagged for legal escalation.

Customer: {customer_name} ({customer_email})
Case ID: {case_id}
Invoice: {invoice_number}
Detected Keywords: {keywords_found}

Email Content:
{email_body}

Please review immediately and take appropriate action.
```

### 7. Cache Layer

**Responsibility**: Cache frequently accessed data in Redis to reduce database load.

**Interface**:
```python
class CacheLayer:
    async def get(self, key: str) -> Optional[Any]
    async def set(self, key: str, value: Any, ttl: int = 3600) -> None
    async def delete(self, key: str) -> None
    async def get_or_fetch(self, key: str, fetch_func: Callable) -> Any
```

**Caching Strategy**:

1. **Customer Data**:
   - Key: `customer:{customer_id}`
   - TTL: 1 hour
   - Data: Customer profile, contact info, account status

2. **Invoice Data**:
   - Key: `invoice:{invoice_id}`
   - TTL: 1 hour
   - Data: Invoice details, amount, due date, status

3. **Session Memory**:
   - Key: `session:{email_thread_id}`
   - TTL: 24 hours
   - Data: Recent conversation context, previous intents

4. **Vector Context**:
   - Key: `vector:{customer_id}:{query_hash}`
   - TTL: 30 minutes
   - Data: Cached RAG retrieval results

**Cache Invalidation**:
- Invalidate on data updates (payment received, promise updated)
- Use Redis pub/sub for distributed cache invalidation
- Implement cache-aside pattern (check cache, fetch from DB on miss, populate cache)

**Performance Requirements**:
- Cache hit latency: < 50ms
- Cache miss: fetch from PostgreSQL and populate

### 8. Database Manager

**Responsibility**: Manage PostgreSQL database operations using SQLAlchemy ORM.

**Interface**:
```python
class DatabaseManager:
    async def get_customer(self, customer_id: str) -> Customer
    async def get_invoice(self, invoice_id: str) -> Invoice
    async def update_payment_promise(self, invoice_id: str, promise_date: date) -> None
    async def create_case(self, customer_id: str, invoice_id: str) -> Case
    async def update_case_escalation(self, case_id: str, escalated: bool) -> None
```

**Transaction Management**:
- Use SQLAlchemy async sessions
- Implement automatic rollback on errors
- Retry deadlocks up to 5 times
- Use connection pooling (min: 5, max: 20 connections)

## Data Models

### Database Schema (PostgreSQL)

```python
# customers table
class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    phone = Column(String)
    address = Column(Text)
    account_status = Column(Enum("active", "suspended", "closed"), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    invoices = relationship("Invoice", back_populates="customer")
    cases = relationship("Case", back_populates="customer")

# invoices table
class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False, index=True)
    invoice_number = Column(String, unique=True, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(Enum("pending", "paid", "overdue", "disputed"), default="pending")
    promise_to_pay_date = Column(Date, nullable=True)
    promise_updated_at = Column(DateTime, nullable=True)
    promise_source = Column(String, nullable=True)  # "AI agent" or "human collector"
    pdf_path = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    customer = relationship("Customer", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice")
    cases = relationship("Case", back_populates="invoice")

# payments table
class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(String, primary_key=True)
    invoice_id = Column(String, ForeignKey("invoices.id"), nullable=False, index=True)
    amount = Column(Numeric(10, 2), nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_method = Column(String, nullable=True)
    reference_number = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="payments")

# cases table
class Case(Base):
    __tablename__ = "cases"
    
    id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False, index=True)
    invoice_id = Column(String, ForeignKey("invoices.id"), nullable=False, index=True)
    status = Column(Enum("open", "in_progress", "escalated", "resolved", "closed"), default="open")
    escalation_flag = Column(Boolean, default=False, index=True)
    escalation_reason = Column(Text, nullable=True)
    escalated_at = Column(DateTime, nullable=True)
    assigned_collector = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    customer = relationship("Customer", back_populates="cases")
    invoice = relationship("Invoice", back_populates="cases")
    email_threads = relationship("EmailThread", back_populates="case")

# email_threads table
class EmailThread(Base):
    __tablename__ = "email_threads"
    
    id = Column(String, primary_key=True)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False, index=True)
    sender = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    intent = Column(String, nullable=True)
    intent_confidence = Column(Numeric(3, 2), nullable=True)
    response_body = Column(Text, nullable=True)
    response_sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    case = relationship("Case", back_populates="email_threads")
```

### Email Data Model

```python
@dataclass
class Email:
    id: str
    sender: str
    subject: str
    body: str
    html_body: Optional[str]
    attachments: List[Attachment]
    received_at: datetime
    thread_id: Optional[str]

@dataclass
class Attachment:
    filename: str
    content_type: str
    size: int
    data: bytes
```

### Intent Classification Model

```python
@dataclass
class IntentResult:
    intent: str  # payment_confirmation, dispute, negotiation, document_request, legal_threat, general_inquiry
    confidence: float  # 0.0 to 1.0
    reasoning: str
    requires_human_review: bool
```

### Vector Context Model

```python
@dataclass
class VectorContext:
    id: str
    content: str
    document_type: str  # invoice_note, contract_term, payment_history
    customer_id: str
    relevance_score: float
    metadata: dict
```

### Tool Execution Model

```python
@dataclass
class ToolExecutionResult:
    tool_name: str
    params: dict
    result: Any
    success: bool
    error: Optional[str]
    execution_time: float
```

## API Specifications

### FastAPI Endpoints

```python
# Health check
GET /health
Response: {"status": "healthy", "timestamp": "2024-01-15T10:30:00Z"}

# Process email manually (for testing)
POST /api/v1/process-email
Request Body:
{
  "sender": "customer@example.com",
  "subject": "Invoice question",
  "body": "Can you send me my latest invoice?"
}
Response:
{
  "email_id": "email_123",
  "intent": "document_request",
  "confidence": 0.95,
  "response_sent": true,
  "escalated": false,
  "processing_time": 12.5
}

# Get case status
GET /api/v1/cases/{case_id}
Response:
{
  "case_id": "case_123",
  "customer_id": "cust_456",
  "status": "in_progress",
  "escalation_flag": false,
  "created_at": "2024-01-15T10:30:00Z"
}

# Manual escalation
POST /api/v1/cases/{case_id}/escalate
Request Body:
{
  "reason": "Customer requested supervisor"
}
Response:
{
  "case_id": "case_123",
  "escalated": true,
  "escalated_at": "2024-01-15T10:35:00Z"
}

# Embed documents (admin endpoint)
POST /api/v1/admin/embed-documents
Request Body:
{
  "documents": [
    {
      "content": "Invoice note text...",
      "document_type": "invoice_note",
      "customer_id": "cust_123"
    }
  ]
}
Response:
{
  "embedded_count": 1,
  "success": true
}
```

### External API Integrations

**Gemini Vertex AI**:
```python
# Intent classification
POST https://us-central1-aiplatform.googleapis.com/v1/projects/{project}/locations/us-central1/publishers/google/models/gemini-1.5-flash:generateContent
Headers:
  Authorization: Bearer {token}
  Content-Type: application/json
Body:
{
  "contents": [{
    "role": "user",
    "parts": [{"text": "{prompt}"}]
  }],
  "generationConfig": {
    "temperature": 0.2,
    "maxOutputTokens": 1024
  }
}

# Text embedding
POST https://us-central1-aiplatform.googleapis.com/v1/projects/{project}/locations/us-central1/publishers/google/models/text-embedding-004:predict
Body:
{
  "instances": [{"content": "{text}"}]
}
```

**Pinecone**:
```python
# Query vectors
POST https://{index-name}-{project-id}.svc.{environment}.pinecone.io/query
Headers:
  Api-Key: {api_key}
  Content-Type: application/json
Body:
{
  "vector": [0.123, 0.456, ...],
  "topK": 5,
  "includeMetadata": true,
  "filter": {"customer_id": "cust_123"}
}

# Upsert vectors
POST https://{index-name}-{project-id}.svc.{environment}.pinecone.io/vectors/upsert
Body:
{
  "vectors": [
    {
      "id": "doc_123",
      "values": [0.123, 0.456, ...],
      "metadata": {"customer_id": "cust_123", "document_type": "invoice_note"}
    }
  ]
}
```



## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property Reflection

After analyzing all acceptance criteria, I identified several areas where properties can be consolidated to eliminate redundancy:

- **Email parsing properties (1.3, 19.1)**: Both test that all fields are extracted from emails - can be combined into one comprehensive property
- **Attachment properties (8.1, 8.2)**: Both test document attachment for document requests - can be combined into one property about attachment inclusion
- **Retry properties (1.4, 14.1)**: Both test retry behavior with exponential backoff - can be combined into one general retry property
- **Logging properties (1.5, 5.5, 15.3, 15.4)**: Multiple properties about logging completeness - can be consolidated into fewer comprehensive properties
- **Database update properties (9.3, 9.4)**: Both test database updates for payment promises - can be combined into one property

### Property 1: Email Field Extraction Completeness

*For any* valid email message, parsing SHALL extract all required fields (sender, subject, body, attachments) into the structured Email object.

**Validates: Requirements 1.3, 19.1**

### Property 2: Retry Behavior with Exponential Backoff

*For any* failed external operation (email retrieval, API call), the system SHALL retry exactly 3 times with exponential backoff intervals (1s, 2s, 4s).

**Validates: Requirements 1.4, 14.1**

### Property 3: Operation Logging Completeness

*For any* system operation (email retrieval, tool invocation, LLM call), a structured JSON log entry SHALL be created containing timestamp, log level, component name, and message.

**Validates: Requirements 1.5, 5.5, 15.1, 15.2, 15.3**

### Property 4: Intent Classification Uniqueness

*For any* email processed, the Intent_Classifier SHALL return exactly one Customer_Intent category, not zero or multiple.

**Validates: Requirements 2.2**

### Property 5: Confidence Score Range Validation

*For any* intent classification result, the confidence score SHALL be in the range [0.0, 1.0].

**Validates: Requirements 2.4**

### Property 6: Human Review Flagging

*For any* classification result with confidence score below 0.7, the requires_human_review flag SHALL be set to true.

**Validates: Requirements 2.5**

### Property 7: Context Retrieval Count

*For any* RAG query, the system SHALL retrieve at most 5 Vector_Context chunks (or fewer if insufficient documents exist in the vector store).

**Validates: Requirements 3.2**

### Property 8: Context Injection into Prompts

*For any* response generation request, the retrieved Vector_Context SHALL be included in the LLM prompt.

**Validates: Requirements 3.5**

### Property 9: Cache-First Data Access

*For any* customer data request, the Cache_Layer SHALL check Redis before querying PostgreSQL.

**Validates: Requirements 4.1**

### Property 10: Cache TTL Configuration

*For any* customer data stored in Redis, the cache expiration SHALL be set to 3600 seconds (1 hour).

**Validates: Requirements 4.3**

### Property 11: Cache Population on Miss

*For any* cache miss, after retrieving data from PostgreSQL, the data SHALL be stored in Redis with appropriate TTL.

**Validates: Requirements 4.5**

### Property 12: Tool Result Propagation

*For any* tool execution, the results SHALL be passed back to the LLM in subsequent reasoning steps.

**Validates: Requirements 5.4**

### Property 13: Customer Identification from Email

*For any* document request email, the system SHALL extract the customer identifier from the sender email address.

**Validates: Requirements 6.1**

### Property 14: Document Not Found Error Handling

*For any* document request where the requested document does not exist, the system SHALL generate an error response explaining the missing document.

**Validates: Requirements 6.5**

### Property 15: Response Content Validation

*For any* generated email response, the content SHALL not contain placeholder text patterns (e.g., "[name]", "TODO", "{{variable}}") or incomplete sentences.

**Validates: Requirements 7.5**

### Property 16: Document Attachment Inclusion

*For any* document request intent, the reply email SHALL include the requested invoice and statement PDF files as attachments.

**Validates: Requirements 8.1, 8.2**

### Property 17: Attachment Size Validation

*For any* email attachment, the file size SHALL not exceed 10 MB (10,485,760 bytes).

**Validates: Requirements 8.4**

### Property 18: Attachment Failure Fallback

*For any* attachment that fails to attach (due to size or other errors), the email body SHALL include a download link for the document.

**Validates: Requirements 8.5**

### Property 19: Promise Date Extraction

*For any* negotiation intent email containing a date reference, the system SHALL extract the Promise_To_Pay date.

**Validates: Requirements 9.1**

### Property 20: Payment Promise Database Update

*For any* extracted Promise_To_Pay date, the system SHALL update the invoices table with the promise_to_pay_date, promise_updated_at timestamp, and promise_source set to "AI agent".

**Validates: Requirements 9.2, 9.3, 9.4**

### Property 21: Promise Confirmation in Response

*For any* payment promise recorded, the generated email response SHALL mention the committed payment date.

**Validates: Requirements 9.5**

### Property 22: Legal Keyword Escalation

*For any* email containing Legal_Keywords (lawsuit, attorney, court, legal notice, bankruptcy), the escalation_flag SHALL be set to true in the cases table.

**Validates: Requirements 10.2**

### Property 23: Escalation Tool Invocation

*For any* escalated case, the escalate_to_collector tool SHALL be called with the case identifier.

**Validates: Requirements 10.3**

### Property 24: Automated Reply Prevention on Escalation

*For any* case with escalation_flag set to true, the system SHALL not send an automated email reply.

**Validates: Requirements 10.5**

### Property 25: Foreign Key Constraint Enforcement

*For any* database insert or update operation, invalid foreign key references SHALL be rejected by the database.

**Validates: Requirements 11.3**

### Property 26: Transaction Rollback on Failure

*For any* database operation that fails, the transaction SHALL be rolled back and an error SHALL be logged.

**Validates: Requirements 11.5**

### Property 27: Vector Metadata Completeness

*For any* vector embedding stored in Pinecone, the metadata SHALL include document_type, customer_id, and timestamp fields.

**Validates: Requirements 12.3**

### Property 28: Embedding Dimensionality Consistency

*For any* text embedding generated, the vector dimension SHALL match the embedding model's output dimension (768 for text-embedding-004).

**Validates: Requirements 12.5**

### Property 29: Concurrent Processing Limit

*For any* point in time during email processing, the number of concurrent operations SHALL not exceed 10.

**Validates: Requirements 13.2**

### Property 30: Failure Isolation

*For any* email processing task that fails, other concurrent email processing tasks SHALL continue executing without interruption.

**Validates: Requirements 13.3**

### Property 31: Failed Email Queue Placement

*For any* email that exhausts retry attempts, the email SHALL be moved to the failed queue and a failure log entry SHALL be created.

**Validates: Requirements 14.2**

### Property 32: Error Classification

*For any* error encountered, the system SHALL correctly classify it as either retryable (network timeout, rate limit) or permanent (authentication failure, invalid data).

**Validates: Requirements 14.3**

### Property 33: Database Deadlock Retry

*For any* database deadlock error, the system SHALL retry the transaction exactly 5 times before failing.

**Validates: Requirements 14.4**

### Property 34: Error Rate Alerting

*For any* 10-minute window where error rate exceeds 5%, an alert SHALL be sent to administrators.

**Validates: Requirements 14.5**

### Property 35: Email Processing Lifecycle Logging

*For any* email processed, log entries SHALL exist for processing start, processing end, and outcome (success/failure/escalation).

**Validates: Requirements 15.4**

### Property 36: Required Configuration Validation

*For any* startup attempt with missing required configuration (database connection, Redis connection, email credentials, LLM API keys, Pinecone API keys), the system SHALL fail immediately with a descriptive error.

**Validates: Requirements 16.2, 16.3**

### Property 37: Sensitive Configuration Redaction

*For any* log entry, sensitive configuration values (passwords, API keys, tokens) SHALL not appear in the log output.

**Validates: Requirements 16.5**

### Property 38: Email Parsing Error Messages

*For any* email parsing failure, the error message SHALL indicate which specific field (sender, subject, body, attachments) could not be parsed.

**Validates: Requirements 19.2**

### Property 39: Email Round-Trip Preservation

*For any* valid Email object, the sequence parse → pretty_print → parse SHALL produce an equivalent Email object with the same field values.

**Validates: Requirements 19.4**

### Property 40: Multipart MIME Handling

*For any* multipart MIME email with both plain text and HTML bodies, the Email_Processor SHALL extract both body variants.

**Validates: Requirements 19.5**

### Property 41: Document Retrieval Round-Trip

*For any* document embedded in the vector store, querying with the original document text SHALL return that document in the top 5 results.

**Validates: Requirements 20.2, 20.3**

### Property 42: Embedding Determinism

*For any* text input, embedding the same text multiple times SHALL produce identical vector representations.

**Validates: Requirements 20.4**

### Property 43: Relevance Score Threshold

*For any* Vector_Context retrieved from Pinecone, the relevance score SHALL be greater than or equal to 0.6.

**Validates: Requirements 20.5**

## Error Handling

### Error Categories

The system distinguishes between three types of errors:

1. **Retryable Errors**: Transient failures that may succeed on retry
   - Network timeouts
   - Rate limiting (429 responses)
   - Temporary service unavailability (503 responses)
   - Database connection timeouts
   - Redis connection failures

2. **Permanent Errors**: Failures that will not succeed on retry
   - Authentication failures (401, 403)
   - Invalid request format (400)
   - Resource not found (404)
   - Invalid data format
   - Schema validation errors

3. **Critical Errors**: Errors requiring immediate attention
   - Database corruption
   - Configuration errors
   - Legal escalation detection
   - Error rate threshold exceeded

### Retry Strategy

```python
# Exponential backoff configuration
MAX_RETRIES = 3
BASE_DELAY = 1.0  # seconds
MAX_DELAY = 30.0  # seconds

async def retry_with_backoff(func, *args, **kwargs):
    for attempt in range(MAX_RETRIES):
        try:
            return await func(*args, **kwargs)
        except RetryableError as e:
            if attempt == MAX_RETRIES - 1:
                raise
            delay = min(BASE_DELAY * (2 ** attempt), MAX_DELAY)
            await asyncio.sleep(delay)
            logger.warning(f"Retry attempt {attempt + 1}/{MAX_RETRIES} after {delay}s")
```

### Error Handling Patterns

**Email Processing Errors**:
- Parse failures: Log error, move to failed queue, alert if rate > 5%
- Classification failures: Flag for human review, log error
- Retrieval failures: Retry 3 times, then move to failed queue

**Database Errors**:
- Deadlocks: Retry transaction up to 5 times
- Connection failures: Retry with exponential backoff
- Constraint violations: Log error, return descriptive message
- All failures: Automatic transaction rollback

**External API Errors**:
- LLM API failures: Retry 3 times with backoff
- Pinecone failures: Retry 3 times with backoff
- SMTP failures: Retry 3 times, then queue for manual review
- Rate limiting: Implement exponential backoff with jitter

**Cache Errors**:
- Redis connection failures: Fall back to direct database access
- Cache corruption: Clear cache entry, fetch from database
- Serialization errors: Log error, bypass cache

### Circuit Breaker Pattern

For external services (LLM API, Pinecone), implement circuit breaker:

```python
# Circuit breaker states
CLOSED: Normal operation, requests pass through
OPEN: Too many failures, requests fail immediately
HALF_OPEN: Testing if service recovered

# Configuration
FAILURE_THRESHOLD = 5  # failures before opening
TIMEOUT = 60  # seconds before attempting recovery
SUCCESS_THRESHOLD = 2  # successes before closing
```

### Error Logging

All errors are logged with structured JSON format:

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "ERROR",
  "component": "intent_classifier",
  "error_type": "LLMAPIError",
  "error_message": "Rate limit exceeded",
  "retryable": true,
  "attempt": 2,
  "email_id": "email_123",
  "customer_id": "cust_456",
  "stack_trace": "..."
}
```

### Alerting Thresholds

- Error rate > 5% over 10 minutes: Alert administrators
- Legal escalation detected: Immediate notification
- Database connection failures: Alert after 3 consecutive failures
- LLM API failures: Alert after 10 failures in 5 minutes
- Failed queue size > 100: Alert administrators

## Testing Strategy

### Dual Testing Approach

The system requires both unit testing and property-based testing for comprehensive coverage:

**Unit Tests**: Focus on specific examples, edge cases, and integration points
- Specific email parsing examples (plain text, HTML, multipart)
- Error handling scenarios (network failures, invalid data)
- Database constraint violations
- Legal keyword detection with specific phrases
- Tool execution with mock responses
- Edge cases: empty emails, oversized attachments, malformed MIME

**Property-Based Tests**: Verify universal properties across randomized inputs
- Email parsing round-trip (Property 39)
- Vector embedding round-trip (Property 41)
- Retry behavior consistency (Property 2)
- Confidence score ranges (Property 5)
- Cache behavior (Properties 9, 10, 11)
- Concurrent processing limits (Property 29)

### Property-Based Testing Configuration

**Framework**: Use `hypothesis` library for Python property-based testing

**Configuration**:
```python
from hypothesis import given, settings
import hypothesis.strategies as st

# Minimum 100 iterations per property test
@settings(max_examples=100)
@given(email=email_strategy())
def test_property_39_email_round_trip(email):
    """
    Feature: ai-collections-agent, Property 39: Email Round-Trip Preservation
    For any valid Email object, parse → pretty_print → parse produces equivalent object
    """
    parsed = parse_email(email)
    printed = pretty_print(parsed)
    reparsed = parse_email(printed)
    assert parsed == reparsed
```

**Test Tagging**: Each property test references its design document property:
```python
# Format: Feature: {feature_name}, Property {number}: {property_text}
"""
Feature: ai-collections-agent, Property 1: Email Field Extraction Completeness
For any valid email message, parsing SHALL extract all required fields
"""
```

### Test Coverage Requirements

**Unit Test Coverage**:
- Email Processor: 90% code coverage
- Intent Classifier: 85% code coverage (LLM calls mocked)
- RAG Engine: 85% code coverage (Pinecone calls mocked)
- Tool Orchestrator: 90% code coverage
- Response Generator: 85% code coverage (LLM calls mocked)
- Escalation Manager: 95% code coverage
- Cache Layer: 90% code coverage
- Database Manager: 90% code coverage

**Property Test Coverage**:
- All 43 correctness properties must have corresponding property-based tests
- Each test runs minimum 100 iterations
- Tests use randomized inputs via hypothesis strategies

### Test Data Strategies

**Email Generation Strategy**:
```python
@st.composite
def email_strategy(draw):
    return Email(
        id=draw(st.uuids()),
        sender=draw(st.emails()),
        subject=draw(st.text(min_size=1, max_size=200)),
        body=draw(st.text(min_size=1, max_size=5000)),
        html_body=draw(st.one_of(st.none(), st.text())),
        attachments=draw(st.lists(attachment_strategy(), max_size=5)),
        received_at=draw(st.datetimes()),
        thread_id=draw(st.one_of(st.none(), st.uuids()))
    )
```

**Vector Context Strategy**:
```python
@st.composite
def vector_context_strategy(draw):
    return VectorContext(
        id=draw(st.uuids()),
        content=draw(st.text(min_size=10, max_size=1000)),
        document_type=draw(st.sampled_from(["invoice_note", "contract_term", "payment_history"])),
        customer_id=draw(st.text(min_size=1, max_size=50)),
        relevance_score=draw(st.floats(min_value=0.6, max_value=1.0)),
        metadata=draw(st.dictionaries(st.text(), st.text()))
    )
```

### Integration Testing

**Email Flow Integration Test**:
1. Send test email to monitored inbox
2. Verify email is retrieved within 60 seconds
3. Verify intent classification completes
4. Verify context retrieval from Pinecone
5. Verify tool execution
6. Verify response generation
7. Verify email sent via SMTP

**Database Integration Test**:
1. Test all CRUD operations on each table
2. Verify foreign key constraints
3. Test transaction rollback on errors
4. Test concurrent access and deadlock handling
5. Verify migration scripts

**Cache Integration Test**:
1. Test cache hit/miss scenarios
2. Verify TTL expiration
3. Test cache invalidation
4. Verify fallback to database on Redis failure

### Performance Testing

**Load Testing**:
- Simulate 100 concurrent emails
- Verify processing time < 15 seconds per email
- Verify no more than 10 concurrent operations
- Monitor database connection pool usage
- Monitor Redis memory usage

**Stress Testing**:
- Test with 1000 emails in queue
- Verify system remains responsive
- Verify error handling under load
- Monitor resource usage (CPU, memory, network)

### Security Testing

**Input Validation**:
- Test with malicious email content (SQL injection attempts, XSS)
- Test with oversized attachments
- Test with malformed MIME structures
- Verify all inputs are sanitized

**Authentication Testing**:
- Test with invalid API keys
- Test with expired credentials
- Verify secure credential storage
- Verify no credentials in logs

### Monitoring and Observability

**Metrics to Track**:
- Email processing rate (emails/minute)
- Average processing time per email
- Intent classification accuracy (manual review rate)
- Cache hit rate
- Error rate by component
- LLM API latency
- Pinecone query latency
- Database query latency
- Escalation rate

**Dashboards**:
- Real-time email processing status
- Error rate trends
- Performance metrics (latency percentiles)
- Resource utilization (CPU, memory, connections)
- Cost tracking (LLM API calls, Pinecone queries)

## Implementation Approach

### Phase 1: Foundation (Week 1-2)

**Deliverables**:
- Project structure and module organization
- Database schema and migrations
- SQLAlchemy models
- Configuration management
- Structured logging setup
- Docker containerization

**Tasks**:
1. Create project structure with all modules
2. Implement Database Manager with SQLAlchemy models
3. Set up PostgreSQL with initial schema
4. Implement configuration loading from environment variables
5. Set up structured JSON logging
6. Create Dockerfile and docker-compose.yml
7. Write unit tests for database operations

### Phase 2: Email Processing (Week 3)

**Deliverables**:
- Email Processor with IMAP/Gmail API integration
- Email parsing and serialization
- Retry logic with exponential backoff
- Email round-trip property tests

**Tasks**:
1. Implement IMAP email fetching
2. Implement email parsing (multipart MIME support)
3. Implement pretty printer for emails
4. Add retry logic with exponential backoff
5. Write property test for email round-trip (Property 39)
6. Write unit tests for edge cases

### Phase 3: LLM Integration (Week 4)

**Deliverables**:
- Intent Classifier with Gemini Vertex integration
- Response Generator with LLM prompts
- Confidence scoring and human review flagging

**Tasks**:
1. Implement Gemini Vertex API client
2. Implement Intent Classifier with prompt engineering
3. Implement Response Generator with prompt templates
4. Add confidence score validation
5. Write property tests for classification (Properties 4, 5, 6)
6. Write unit tests with mocked LLM responses

### Phase 4: RAG Engine (Week 5)

**Deliverables**:
- RAG Engine with Pinecone integration
- Text embedding with Vertex AI
- Vector storage and retrieval
- Embedding round-trip property tests

**Tasks**:
1. Implement Pinecone client
2. Implement text embedding with Vertex AI
3. Implement vector storage with metadata
4. Implement semantic search and retrieval
5. Write property test for embedding round-trip (Property 41)
6. Write property tests for embedding consistency (Property 42)
7. Write unit tests for retrieval

### Phase 5: Caching Layer (Week 6)

**Deliverables**:
- Redis cache integration
- Cache-aside pattern implementation
- TTL management
- Cache property tests

**Tasks**:
1. Implement Redis client
2. Implement cache-aside pattern
3. Add TTL configuration for different data types
4. Implement cache invalidation
5. Write property tests for cache behavior (Properties 9, 10, 11)
6. Write unit tests for cache failures

### Phase 6: Tool Orchestration (Week 7)

**Deliverables**:
- Tool Orchestrator with 6 tools
- LLM-based tool selection
- Multi-step tool execution
- Tool logging

**Tasks**:
1. Implement Tool Orchestrator framework
2. Implement all 6 tools (fetch_invoice, fetch_statement, update_payment_promise, search_vector_context, send_email_reply, escalate_to_collector)
3. Implement LLM-based tool selection
4. Add tool result propagation
5. Write property tests for tool execution (Property 12)
6. Write unit tests for each tool

### Phase 7: Escalation Management (Week 8)

**Deliverables**:
- Escalation Manager with legal keyword detection
- Notification system
- Automated reply prevention

**Tasks**:
1. Implement legal keyword scanning
2. Implement escalation flag setting
3. Implement collector notification
4. Add automated reply prevention logic
5. Write property tests for escalation (Properties 22, 23, 24)
6. Write unit tests for keyword detection

### Phase 8: Error Handling and Resilience (Week 9)

**Deliverables**:
- Comprehensive error handling
- Circuit breaker implementation
- Failed queue management
- Error alerting

**Tasks**:
1. Implement error classification (retryable vs permanent)
2. Add circuit breaker for external services
3. Implement failed queue
4. Add error rate monitoring and alerting
5. Write property tests for error handling (Properties 31, 32, 33, 34)
6. Write unit tests for error scenarios

### Phase 9: Integration and Testing (Week 10)

**Deliverables**:
- End-to-end integration tests
- Property-based test suite (all 43 properties)
- Performance testing results
- Security testing results

**Tasks**:
1. Write integration tests for complete email flow
2. Implement all 43 property-based tests
3. Run load testing and optimize bottlenecks
4. Conduct security testing
5. Fix bugs and issues found during testing

### Phase 10: Deployment and Documentation (Week 11-12)

**Deliverables**:
- Production-ready deployment
- Comprehensive documentation
- Monitoring dashboards
- Runbooks for operations

**Tasks**:
1. Set up production environment
2. Configure monitoring and alerting
3. Write README with setup instructions
4. Write API documentation
5. Create operational runbooks
6. Conduct final security review
7. Deploy to production

### Development Best Practices

**Code Quality**:
- Use type hints throughout (Python 3.11+)
- Follow PEP 8 style guide
- Use `black` for code formatting
- Use `mypy` for static type checking
- Use `ruff` for linting

**Version Control**:
- Feature branch workflow
- Pull request reviews required
- Automated CI/CD pipeline
- Semantic versioning

**Documentation**:
- Docstrings for all public functions
- Type annotations for all parameters
- README with setup instructions
- API documentation with examples
- Architecture decision records (ADRs)

**Security**:
- Never commit secrets to version control
- Use environment variables for all credentials
- Implement rate limiting on API endpoints
- Sanitize all user inputs
- Regular dependency updates for security patches

### Deployment Architecture

**Container Orchestration**:
```yaml
# docker-compose.yml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - GEMINI_API_KEY=${GEMINI_API_KEY}
      - PINECONE_API_KEY=${PINECONE_API_KEY}
    depends_on:
      - postgres
      - redis
  
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=collections_agent
      - POSTGRES_USER=${DB_USER}
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

**Environment Configuration**:
```bash
# .env.example
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/collections_agent

# Redis
REDIS_URL=redis://localhost:6379/0

# Email
IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USER=agent@company.com
IMAP_PASSWORD=app_specific_password
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587

# LLM
GEMINI_PROJECT_ID=your-gcp-project
GEMINI_LOCATION=us-central1
GEMINI_API_KEY=your-api-key

# Pinecone
PINECONE_API_KEY=your-pinecone-key
PINECONE_ENVIRONMENT=us-west1-gcp
PINECONE_INDEX_NAME=collections-agent

# Application
LOG_LEVEL=INFO
MAX_CONCURRENT_EMAILS=10
RETRY_MAX_ATTEMPTS=3
CACHE_TTL_SECONDS=3600
```

**Scaling Considerations**:
- Horizontal scaling: Run multiple app containers behind load balancer
- Database: Use connection pooling, consider read replicas for heavy read loads
- Redis: Use Redis Cluster for high availability
- LLM API: Implement request queuing to manage rate limits
- Pinecone: Use namespace partitioning for multi-tenancy

### Monitoring and Alerting Setup

**Prometheus Metrics**:
```python
from prometheus_client import Counter, Histogram, Gauge

# Metrics
emails_processed = Counter('emails_processed_total', 'Total emails processed', ['status'])
processing_time = Histogram('email_processing_seconds', 'Email processing time')
concurrent_operations = Gauge('concurrent_operations', 'Current concurrent operations')
error_rate = Counter('errors_total', 'Total errors', ['component', 'error_type'])
llm_api_calls = Counter('llm_api_calls_total', 'Total LLM API calls', ['operation'])
cache_hits = Counter('cache_hits_total', 'Total cache hits')
cache_misses = Counter('cache_misses_total', 'Total cache misses')
```

**Alert Rules**:
```yaml
# alerts.yml
groups:
  - name: collections_agent
    rules:
      - alert: HighErrorRate
        expr: rate(errors_total[10m]) > 0.05
        annotations:
          summary: "Error rate exceeds 5% over 10 minutes"
      
      - alert: LegalEscalation
        expr: increase(escalations_total[1m]) > 0
        annotations:
          summary: "Legal escalation detected"
      
      - alert: DatabaseConnectionFailure
        expr: database_connection_errors > 3
        annotations:
          summary: "Multiple database connection failures"
      
      - alert: HighProcessingTime
        expr: histogram_quantile(0.95, email_processing_seconds) > 15
        annotations:
          summary: "95th percentile processing time exceeds 15 seconds"
```

This comprehensive design provides a solid foundation for implementing the AI-powered Collections Agent with all required features, proper error handling, testing strategies, and deployment considerations.
