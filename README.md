# AI-Powered Collections Agent

An intelligent email automation system that processes inbound customer communications related to outstanding invoices and payments using Large Language Models (LLMs) and Retrieval-Augmented Generation (RAG).

## Features

- **Automated Email Processing**: Ingests emails via IMAP/Gmail API
- **Intent Classification**: Uses Google Gemini Vertex AI to understand customer intent
- **Context Retrieval**: Leverages Pinecone vector store for relevant customer history
- **Tool-Based Orchestration**: 6 specialized tools for autonomous decision-making
- **Legal Escalation**: Automatic detection and escalation of legal threats
- **Payment Promise Tracking**: Records and tracks customer payment commitments
- **Asynchronous Processing**: Handles multiple emails concurrently

## Technology Stack

- **Backend**: FastAPI (Python 3.11+)
- **LLM**: Google Gemini Vertex AI
- **Vector Store**: Pinecone
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Cache**: Redis
- **Email**: IMAP/Gmail API (ingestion), SMTP (sending)
- **Migrations**: Alembic
- **Testing**: Pytest, Hypothesis (property-based testing)

## Prerequisites

- Python 3.11 or higher
- PostgreSQL 14 or higher
- Redis 6 or higher
- Google Cloud Platform account (for Gemini Vertex AI)
- Pinecone account

**OR**

- Docker and Docker Compose (for containerized deployment)

## Installation

### Option 1: Docker Deployment (Recommended)

The easiest way to run the AI Collections Agent is using Docker Compose, which automatically sets up PostgreSQL, Redis, and the application.

1. **Clone the repository**
```bash
git clone <repository-url>
cd ai-collections-agent
```

2. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

Required environment variables for Docker:
- `GOOGLE_CLOUD_PROJECT`: Your GCP project ID
- `GOOGLE_APPLICATION_CREDENTIALS`: Path to GCP service account key JSON
- `VERTEX_AI_LOCATION`: GCP region (default: us-central1)
- `PINECONE_API_KEY`: Your Pinecone API key
- `PINECONE_ENVIRONMENT`: Pinecone environment (e.g., us-west1-gcp)
- `PINECONE_INDEX_NAME`: Pinecone index name
- `IMAP_HOST`, `IMAP_USERNAME`, `IMAP_PASSWORD`: Email ingestion credentials
- `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`: Email sending credentials
- `COLLECTOR_EMAIL`: Email address for escalation notifications

Optional variables (have defaults):
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: Database credentials
- `APP_PORT`: Application port (default: 8000)
- `LOG_LEVEL`: Logging level (default: INFO)
- `MAX_CONCURRENT_OPERATIONS`: Max concurrent emails (default: 10)

3. **Build and start the containers**
```bash
docker-compose up -d
```

This will start three services:
- `postgres`: PostgreSQL database on port 5432
- `redis`: Redis cache on port 6379
- `app`: FastAPI application on port 8000

4. **Run database migrations**
```bash
docker-compose exec app alembic upgrade head
```

5. **Check application health**
```bash
curl http://localhost:8000/health
```

6. **View logs**
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f app
```

7. **Stop the containers**
```bash
docker-compose down
```

8. **Stop and remove volumes (clean slate)**
```bash
docker-compose down -v
```

### Option 2: Local Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd ai-collections-agent
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

Required environment variables:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `IMAP_HOST`, `IMAP_USERNAME`, `IMAP_PASSWORD`: Email ingestion credentials
- `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`: Email sending credentials
- `GOOGLE_CLOUD_PROJECT`, `GOOGLE_APPLICATION_CREDENTIALS`: Google Cloud AI credentials
- `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`: Pinecone credentials

4. **Set up the database**

Create the PostgreSQL database:
```sql
CREATE DATABASE collections_agent;
```

Run migrations:
```bash
python -m alembic upgrade head
```

Or use the helper script:
```bash
python scripts/migrate.py upgrade
```

5. **Start Redis**
```bash
redis-server
```

## Database Migrations

The project uses Alembic for database schema management.

### Common Migration Commands

```bash
# Apply all pending migrations
python -m alembic upgrade head

# Rollback one migration
python -m alembic downgrade -1

# View current version
python -m alembic current

# View migration history
python -m alembic history

# Create a new migration
python -m alembic revision --autogenerate -m "Description"
```

See [alembic/README.md](alembic/README.md) for detailed migration documentation.

## Database Schema

The system uses the following tables:

- **customers**: Customer account information
- **invoices**: Invoice records with payment promises
- **payments**: Payment transaction records
- **cases**: Collection workflow instances
- **email_threads**: Email conversation history

All tables include proper indexes on foreign keys and frequently queried fields for optimal performance.

## Running the Application

### With Docker

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop services
docker-compose down
```

The application will be available at `http://localhost:8000`.

### Without Docker

#### Development Mode

```bash
uvicorn app.main:app --reload --port 8000
```

#### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Testing

Run all tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=app --cov-report=html
```

Run property-based tests only:
```bash
pytest -k "property"
```

## API Endpoints

- `GET /health` - Health check
- `POST /api/v1/process-email` - Process email manually (testing)
- `GET /api/v1/cases/{case_id}` - Get case status
- `POST /api/v1/cases/{case_id}/escalate` - Manual escalation
- `POST /api/v1/admin/embed-documents` - Embed documents (admin)

## Architecture

The system follows a modular architecture with clear separation of concerns:

- **Email Processor**: Handles email ingestion and parsing
- **Intent Classifier**: Categorizes customer intent using LLM
- **RAG Engine**: Retrieves relevant context from vector store
- **Tool Orchestrator**: Selects and executes appropriate tools
- **Response Generator**: Creates professional email responses
- **Escalation Manager**: Detects legal threats and escalates cases
- **Cache Layer**: Redis-based caching for performance
- **Database Manager**: PostgreSQL operations with SQLAlchemy

## Configuration Profiles

The application supports multiple environment profiles:

- **development**: Local development with debug logging
- **staging**: Pre-production testing environment
- **production**: Production deployment with optimized settings

Set the profile via the `ENVIRONMENT` environment variable.

## Monitoring and Logging

All operations are logged in structured JSON format with:
- Timestamp
- Log level
- Component name
- Message
- Context fields

Sensitive values (passwords, API keys) are automatically redacted from logs.

## Security

- All sensitive configuration is loaded from environment variables
- Credentials are never logged
- Database connections use connection pooling with limits
- Input validation on all API endpoints
- SQL injection protection via SQLAlchemy ORM

## Performance

- Maximum 10 concurrent email processing operations
- Redis caching with 1-hour TTL for customer data
- Database connection pooling (5-20 connections)
- Async I/O throughout the application
- Target: < 15 seconds end-to-end email processing

## Contributing

1. Create a feature branch
2. Make your changes
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

[Your License Here]

## Support

For issues and questions, please open a GitHub issue or contact the development team.
