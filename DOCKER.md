# Docker Quick Reference

This document provides quick reference commands for working with the AI Collections Agent Docker setup.

## Quick Start

### Linux/Mac
```bash
chmod +x docker-start.sh
./docker-start.sh
```

### Windows (PowerShell)
```powershell
.\docker-start.ps1
```

## Common Commands

### Starting and Stopping

```bash
# Start all services
docker-compose up -d

# Start with logs visible
docker-compose up

# Stop all services
docker-compose down

# Stop and remove all data
docker-compose down -v

# Restart all services
docker-compose restart

# Restart specific service
docker-compose restart app
```

### Viewing Logs

```bash
# View all logs
docker-compose logs -f

# View app logs only
docker-compose logs -f app

# View last 100 lines
docker-compose logs --tail=100 app
```

### Database Operations

```bash
# Run migrations
docker-compose exec app alembic upgrade head

# Rollback migration
docker-compose exec app alembic downgrade -1

# Access PostgreSQL
docker-compose exec postgres psql -U postgres -d collections_agent

# Backup database
docker-compose exec postgres pg_dump -U postgres collections_agent > backup.sql

# Restore database
docker-compose exec -T postgres psql -U postgres collections_agent < backup.sql
```

### Application Access

```bash
# Access application shell
docker-compose exec app bash

# Run Python commands
docker-compose exec app python -c "from app.config.settings import settings; print(settings)"

# Run tests
docker-compose exec app pytest

# Check health
curl http://localhost:8000/health
```

### Debugging

```bash
# Check service status
docker-compose ps

# View resource usage
docker stats

# Inspect logs for errors
docker-compose logs app | grep ERROR

# Check environment variables
docker-compose exec app env
```

## Service URLs

- **Application**: http://localhost:8000
- **Health Check**: http://localhost:8000/health
- **API Docs**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## Troubleshooting

### Services won't start
```bash
# Check Docker is running
docker ps

# Check logs for errors
docker-compose logs

# Rebuild images
docker-compose build --no-cache
docker-compose up -d
```

### Port conflicts
```bash
# Change ports in .env file
APP_PORT=8001
POSTGRES_PORT=5433
REDIS_PORT=6380

# Or stop conflicting services
docker ps  # Find conflicting containers
docker stop <container-id>
```

### Database connection errors
```bash
# Check PostgreSQL is healthy
docker-compose ps postgres

# Check database logs
docker-compose logs postgres

# Restart database
docker-compose restart postgres
```

### Out of memory
```bash
# Check resource usage
docker stats

# Reduce concurrent operations in .env
MAX_CONCURRENT_OPERATIONS=5

# Increase Docker memory limit in Docker Desktop
```

## Development Workflow

### Code Changes

The docker-compose.yml is configured for hot reload. Code changes in `./app` and `./alembic` are automatically reflected in the running container.

### Running Tests

```bash
# All tests
docker-compose exec app pytest

# Specific test file
docker-compose exec app pytest tests/test_property_3_operation_logging_completeness.py

# With coverage
docker-compose exec app pytest --cov=app --cov-report=html
```

### Creating Migrations

```bash
# Auto-generate migration
docker-compose exec app alembic revision --autogenerate -m "Add new field"

# Create empty migration
docker-compose exec app alembic revision -m "Custom migration"
```

## Production Deployment

For production deployment:

1. Use strong passwords in `.env`
2. Remove volume mounts for code (no hot reload)
3. Set `ENVIRONMENT=production`
4. Set `LOG_LEVEL=WARNING`
5. Use Docker secrets for sensitive data
6. Configure reverse proxy (nginx/traefik)
7. Set up monitoring (Prometheus/Grafana)
8. Configure automated backups

See `docs/docker-deployment.md` for detailed production setup.

## Additional Resources

- [Full Docker Deployment Guide](docs/docker-deployment.md)
- [Main README](README.md)
- [Database Setup Guide](docs/database-setup.md)
