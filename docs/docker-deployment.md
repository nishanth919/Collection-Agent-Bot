# Docker Deployment Guide

This guide provides detailed instructions for deploying the AI Collections Agent using Docker and Docker Compose.

## Overview

The Docker setup includes three services:

1. **PostgreSQL Database** - Stores customer, invoice, payment, and case data
2. **Redis Cache** - Provides caching for frequently accessed data
3. **FastAPI Application** - The main Collections Agent application

All services are connected via a Docker network and include health checks for reliability.

## Prerequisites

- Docker Engine 20.10 or higher
- Docker Compose 2.0 or higher
- At least 2GB of available RAM
- At least 5GB of available disk space

## Quick Start

1. Clone the repository and navigate to the project directory
2. Copy `.env.example` to `.env` and configure your environment variables
3. Run `docker-compose up -d` to start all services
4. Run `docker-compose exec app alembic upgrade head` to apply database migrations
5. Access the application at `http://localhost:8000`

## Configuration

### Environment Variables

Create a `.env` file in the project root with the following variables:

#### Required Variables

```bash
# Google Cloud AI Platform
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
VERTEX_AI_LOCATION=us-central1

# Pinecone Vector Store
PINECONE_API_KEY=your-pinecone-api-key
PINECONE_ENVIRONMENT=us-west1-gcp
PINECONE_INDEX_NAME=collections-agent

# Email Configuration
IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USERNAME=agent@company.com
IMAP_PASSWORD=app_specific_password

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=agent@company.com
SMTP_PASSWORD=app_specific_password

# Escalation
COLLECTOR_EMAIL=collector@company.com
```

#### Optional Variables (with defaults)

```bash
# Database
POSTGRES_DB=collections_agent
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_PORT=5432

# Redis
REDIS_PORT=6379

# Application
APP_PORT=8000
LOG_LEVEL=INFO
ENVIRONMENT=development
MAX_CONCURRENT_OPERATIONS=10
```

### Google Cloud Credentials

For Google Cloud authentication, you have two options:

#### Option 1: Service Account Key File (Recommended for Docker)

1. Create a service account in Google Cloud Console
2. Download the JSON key file
3. Place it in a secure location (e.g., `./secrets/gcp-key.json`)
4. Update `docker-compose.yml` to mount the file:

```yaml
app:
  volumes:
    - ./secrets/gcp-key.json:/app/secrets/gcp-key.json:ro
  environment:
    GOOGLE_APPLICATION_CREDENTIALS: /app/secrets/gcp-key.json
```

#### Option 2: Application Default Credentials

Use the host machine's credentials by mounting the gcloud config:

```yaml
app:
  volumes:
    - ~/.config/gcloud:/root/.config/gcloud:ro
```

## Docker Commands

### Starting Services

```bash
# Start all services in detached mode
docker-compose up -d

# Start with build (if you made code changes)
docker-compose up -d --build

# Start and view logs
docker-compose up
```

### Viewing Logs

```bash
# View logs from all services
docker-compose logs -f

# View logs from specific service
docker-compose logs -f app
docker-compose logs -f postgres
docker-compose logs -f redis

# View last 100 lines
docker-compose logs --tail=100 app
```

### Stopping Services

```bash
# Stop all services (keeps data)
docker-compose down

# Stop and remove volumes (deletes all data)
docker-compose down -v

# Stop specific service
docker-compose stop app
```

### Database Migrations

```bash
# Apply all pending migrations
docker-compose exec app alembic upgrade head

# Rollback one migration
docker-compose exec app alembic downgrade -1

# View current migration version
docker-compose exec app alembic current

# View migration history
docker-compose exec app alembic history
```

### Accessing Services

```bash
# Access application shell
docker-compose exec app bash

# Access PostgreSQL
docker-compose exec postgres psql -U postgres -d collections_agent

# Access Redis CLI
docker-compose exec redis redis-cli

# Run Python commands
docker-compose exec app python -c "print('Hello from container')"
```

### Debugging

```bash
# Check service status
docker-compose ps

# Check service health
docker-compose exec app curl http://localhost:8000/health

# View container resource usage
docker stats

# Inspect container
docker inspect collections-agent-app

# View container environment variables
docker-compose exec app env
```

## Health Checks

All services include health checks:

### PostgreSQL
- Command: `pg_isready -U postgres`
- Interval: 10 seconds
- Timeout: 5 seconds
- Retries: 5

### Redis
- Command: `redis-cli ping`
- Interval: 10 seconds
- Timeout: 5 seconds
- Retries: 5

### Application
- Command: HTTP GET to `/health` endpoint
- Interval: 30 seconds
- Timeout: 10 seconds
- Retries: 3
- Start period: 40 seconds

Check health status:
```bash
docker-compose ps
```

Healthy services will show `(healthy)` in the status column.

## Data Persistence

Data is persisted using Docker volumes:

- `postgres_data`: PostgreSQL database files
- `redis_data`: Redis persistence files

### Backup Data

```bash
# Backup PostgreSQL
docker-compose exec postgres pg_dump -U postgres collections_agent > backup.sql

# Backup Redis
docker-compose exec redis redis-cli SAVE
docker cp collections-agent-redis:/data/dump.rdb ./redis-backup.rdb
```

### Restore Data

```bash
# Restore PostgreSQL
docker-compose exec -T postgres psql -U postgres collections_agent < backup.sql

# Restore Redis
docker cp ./redis-backup.rdb collections-agent-redis:/data/dump.rdb
docker-compose restart redis
```

## Production Deployment

### Security Considerations

1. **Use strong passwords**: Change default PostgreSQL and Redis passwords
2. **Secure credentials**: Use Docker secrets or external secret management
3. **Network isolation**: Use custom networks and firewall rules
4. **Non-root user**: The Dockerfile already uses a non-root user
5. **Read-only filesystem**: Consider mounting volumes as read-only where possible

### Production docker-compose.yml

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_PASSWORD_FILE: /run/secrets/postgres_password
    secrets:
      - postgres_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - backend
    restart: always

  redis:
    image: redis:7-alpine
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    networks:
      - backend
    restart: always

  app:
    build: .
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:${POSTGRES_PASSWORD}@postgres:5432/collections_agent
      REDIS_URL: redis://:${REDIS_PASSWORD}@redis:6379/0
      ENVIRONMENT: production
      LOG_LEVEL: WARNING
    depends_on:
      - postgres
      - redis
    networks:
      - backend
      - frontend
    restart: always

secrets:
  postgres_password:
    file: ./secrets/postgres_password.txt

networks:
  backend:
    internal: true
  frontend:
    driver: bridge

volumes:
  postgres_data:
  redis_data:
```

### Scaling

To run multiple application instances:

```bash
docker-compose up -d --scale app=3
```

Use a reverse proxy (nginx, traefik) for load balancing.

### Monitoring

Add monitoring services to docker-compose.yml:

```yaml
  prometheus:
    image: prom/prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    depends_on:
      - prometheus
```

## Troubleshooting

### Application won't start

1. Check logs: `docker-compose logs app`
2. Verify environment variables: `docker-compose exec app env`
3. Check database connection: `docker-compose exec app python -c "from app.config.settings import settings; print(settings.DATABASE_URL)"`

### Database connection errors

1. Ensure PostgreSQL is healthy: `docker-compose ps postgres`
2. Check database logs: `docker-compose logs postgres`
3. Verify credentials in `.env` file
4. Test connection: `docker-compose exec postgres psql -U postgres -d collections_agent`

### Redis connection errors

1. Ensure Redis is healthy: `docker-compose ps redis`
2. Check Redis logs: `docker-compose logs redis`
3. Test connection: `docker-compose exec redis redis-cli ping`

### Out of memory

1. Check resource usage: `docker stats`
2. Increase Docker memory limit in Docker Desktop settings
3. Reduce `MAX_CONCURRENT_OPERATIONS` in `.env`

### Port already in use

Change the port mapping in `docker-compose.yml`:

```yaml
app:
  ports:
    - "8001:8000"  # Use port 8001 on host
```

Or set `APP_PORT` in `.env`:

```bash
APP_PORT=8001
```

## Development Workflow

### Hot Reload

For development with hot reload, mount the source code:

```yaml
app:
  volumes:
    - ./app:/app/app
    - ./alembic:/app/alembic
  command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

This is already configured in the provided `docker-compose.yml`.

### Running Tests

```bash
# Run all tests
docker-compose exec app pytest

# Run with coverage
docker-compose exec app pytest --cov=app --cov-report=html

# Run specific test
docker-compose exec app pytest tests/test_property_3_operation_logging_completeness.py
```

### Creating Migrations

```bash
# Auto-generate migration
docker-compose exec app alembic revision --autogenerate -m "Add new field"

# Create empty migration
docker-compose exec app alembic revision -m "Custom migration"
```

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [PostgreSQL Docker Image](https://hub.docker.com/_/postgres)
- [Redis Docker Image](https://hub.docker.com/_/redis)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/docker/)
