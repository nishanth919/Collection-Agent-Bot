# Database Setup Guide

This guide covers setting up PostgreSQL for the AI Collections Agent.

## Quick Start

1. **Install PostgreSQL** (if not already installed)
   - Windows: Download from https://www.postgresql.org/download/windows/
   - macOS: `brew install postgresql`
   - Linux: `sudo apt-get install postgresql`

2. **Start PostgreSQL service**
   - Windows: PostgreSQL service should start automatically
   - macOS: `brew services start postgresql`
   - Linux: `sudo systemctl start postgresql`

3. **Create the database**
```bash
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE collections_agent;

# Create user (optional, if not using default)
CREATE USER collections_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE collections_agent TO collections_user;

# Exit psql
\q
```

4. **Configure environment**
Edit `.env` file:
```
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/collections_agent
```

5. **Run migrations**
```bash
python -m alembic upgrade head
```

## Database Schema

### Tables Overview

#### customers
Stores customer account information.

| Column | Type | Description |
|--------|------|-------------|
| id | String | Primary key |
| email | String | Unique email address (indexed) |
| name | String | Customer name |
| phone | String | Phone number (optional) |
| address | Text | Mailing address (optional) |
| account_status | Enum | active, suspended, closed |
| created_at | DateTime | Record creation timestamp |
| updated_at | DateTime | Last update timestamp |

#### invoices
Stores invoice records with payment promises.

| Column | Type | Description |
|--------|------|-------------|
| id | String | Primary key |
| customer_id | String | Foreign key to customers (indexed) |
| invoice_number | String | Unique invoice number (indexed) |
| amount | Numeric(10,2) | Invoice amount |
| due_date | Date | Payment due date |
| status | Enum | pending, paid, overdue, disputed |
| promise_to_pay_date | Date | Customer's promised payment date |
| promise_updated_at | DateTime | When promise was recorded |
| promise_source | String | "AI agent" or "human collector" |
| pdf_path | String | Path to invoice PDF |
| notes | Text | Additional notes |
| created_at | DateTime | Record creation timestamp |
| updated_at | DateTime | Last update timestamp |

#### payments
Stores payment transaction records.

| Column | Type | Description |
|--------|------|-------------|
| id | String | Primary key |
| invoice_id | String | Foreign key to invoices (indexed) |
| amount | Numeric(10,2) | Payment amount |
| payment_date | Date | Date payment was made |
| payment_method | String | Payment method (optional) |
| reference_number | String | Transaction reference (optional) |
| notes | Text | Additional notes |
| created_at | DateTime | Record creation timestamp |

#### cases
Stores collection workflow instances.

| Column | Type | Description |
|--------|------|-------------|
| id | String | Primary key |
| customer_id | String | Foreign key to customers (indexed) |
| invoice_id | String | Foreign key to invoices (indexed) |
| status | Enum | open, in_progress, escalated, resolved, closed |
| escalation_flag | Boolean | Legal escalation flag (indexed) |
| escalation_reason | Text | Reason for escalation |
| escalated_at | DateTime | When case was escalated |
| assigned_collector | String | Human collector assigned |
| created_at | DateTime | Record creation timestamp |
| updated_at | DateTime | Last update timestamp |

#### email_threads
Stores email conversation history.

| Column | Type | Description |
|--------|------|-------------|
| id | String | Primary key |
| case_id | String | Foreign key to cases (indexed) |
| sender | String | Email sender address |
| subject | String | Email subject |
| body | Text | Email body content |
| intent | String | Classified intent |
| intent_confidence | Numeric(3,2) | Confidence score (0.00-1.00) |
| response_body | Text | Generated response |
| response_sent_at | DateTime | When response was sent |
| created_at | DateTime | Record creation timestamp |

### Relationships

```
customers (1) ──< (N) invoices
customers (1) ──< (N) cases
invoices (1) ──< (N) payments
invoices (1) ──< (N) cases
cases (1) ──< (N) email_threads
```

All foreign keys use `CASCADE` delete to maintain referential integrity.

### Indexes

Performance-critical indexes:
- `customers.email` (unique)
- `invoices.customer_id`
- `invoices.invoice_number` (unique)
- `payments.invoice_id`
- `cases.customer_id`
- `cases.invoice_id`
- `cases.escalation_flag`
- `email_threads.case_id`

## Migration Management

### Creating New Migrations

When you modify models, create a new migration:

```bash
# Auto-generate migration from model changes
python -m alembic revision --autogenerate -m "Add new column to customers"

# Or use the helper script
python scripts/migrate.py create "Add new column to customers"
```

### Applying Migrations

```bash
# Apply all pending migrations
python -m alembic upgrade head

# Apply specific number of migrations
python -m alembic upgrade +2

# Upgrade to specific revision
python -m alembic upgrade abc123
```

### Rolling Back Migrations

```bash
# Rollback one migration
python -m alembic downgrade -1

# Rollback to specific revision
python -m alembic downgrade abc123

# Rollback all migrations
python -m alembic downgrade base
```

### Viewing Migration Status

```bash
# Show current version
python -m alembic current

# Show migration history
python -m alembic history

# Show pending migrations
python -m alembic history --verbose
```

## Backup and Restore

### Backup Database

```bash
# Full database backup
pg_dump -U postgres collections_agent > backup.sql

# Backup with compression
pg_dump -U postgres collections_agent | gzip > backup.sql.gz

# Backup specific tables
pg_dump -U postgres -t customers -t invoices collections_agent > partial_backup.sql
```

### Restore Database

```bash
# Restore from backup
psql -U postgres collections_agent < backup.sql

# Restore from compressed backup
gunzip -c backup.sql.gz | psql -U postgres collections_agent
```

## Troubleshooting

### Connection Issues

**Error: "connection refused"**
- Ensure PostgreSQL is running: `pg_isready`
- Check port: PostgreSQL default is 5432
- Verify credentials in `.env`

**Error: "database does not exist"**
- Create database: `createdb collections_agent`
- Or use SQL: `CREATE DATABASE collections_agent;`

### Migration Issues

**Error: "target database has pending upgrade operations"**
- Check current version: `python -m alembic current`
- Apply pending migrations: `python -m alembic upgrade head`

**Error: "can't locate revision identified by"**
- Check migration history: `python -m alembic history`
- Ensure all migration files are present in `alembic/versions/`

**Error: "relation already exists"**
- Database may have been manually modified
- Option 1: Stamp current version: `python -m alembic stamp head`
- Option 2: Drop and recreate database (development only)

### Performance Issues

**Slow queries**
- Check indexes: `\d+ table_name` in psql
- Analyze query plans: `EXPLAIN ANALYZE SELECT ...`
- Consider adding indexes on frequently queried columns

**Connection pool exhausted**
- Increase pool size in `.env`: `DB_POOL_MAX_SIZE=30`
- Check for connection leaks in application code

## Best Practices

1. **Always backup before migrations** in production
2. **Test migrations** in staging environment first
3. **Use transactions** for data migrations
4. **Keep migrations small** and focused
5. **Document complex migrations** with comments
6. **Never modify applied migrations** - create new ones instead
7. **Use indexes wisely** - they speed up reads but slow down writes

## Monitoring

### Check Database Size

```sql
SELECT pg_size_pretty(pg_database_size('collections_agent'));
```

### Check Table Sizes

```sql
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Check Active Connections

```sql
SELECT count(*) FROM pg_stat_activity WHERE datname = 'collections_agent';
```

### Check Slow Queries

```sql
SELECT 
    query,
    calls,
    total_time,
    mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

## Security

1. **Use strong passwords** for database users
2. **Limit network access** - bind to localhost in development
3. **Use SSL/TLS** for production connections
4. **Regular backups** - automate with cron jobs
5. **Principle of least privilege** - grant only necessary permissions
6. **Keep PostgreSQL updated** - apply security patches

## Additional Resources

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
