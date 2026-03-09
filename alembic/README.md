# Database Migrations with Alembic

This directory contains Alembic database migration scripts for the AI Collections Agent.

## Prerequisites

1. PostgreSQL server must be running
2. Database must be created (default: `collections_agent`)
3. Environment variables must be configured in `.env` file

## Configuration

The database connection is configured via the `DATABASE_URL` environment variable in `.env`:

```
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/collections_agent
```

**Note:** Alembic automatically converts `postgresql+asyncpg://` to `postgresql://` for migration operations since Alembic requires a synchronous driver (psycopg2).

## Common Commands

### Apply all pending migrations (upgrade to latest)
```bash
python -m alembic upgrade head
```

### Rollback one migration
```bash
python -m alembic downgrade -1
```

### Rollback all migrations
```bash
python -m alembic downgrade base
```

### View migration history
```bash
python -m alembic history
```

### View current migration version
```bash
python -m alembic current
```

### Generate a new migration (auto-detect changes)
```bash
python -m alembic revision --autogenerate -m "Description of changes"
```

### Create a blank migration
```bash
python -m alembic revision -m "Description of changes"
```

## Initial Migration

The initial migration (`001_initial_schema_with_all_tables.py`) creates:

### Tables
- **customers**: Customer account information
- **invoices**: Invoice records with payment promises
- **payments**: Payment transaction records
- **cases**: Collection workflow instances
- **email_threads**: Email conversation history

### Indexes
- `customers.email` (unique)
- `invoices.customer_id`
- `invoices.invoice_number` (unique)
- `payments.invoice_id`
- `cases.customer_id`
- `cases.invoice_id`
- `cases.escalation_flag`
- `email_threads.case_id`

### Foreign Keys
- `invoices.customer_id` → `customers.id`
- `payments.invoice_id` → `invoices.id`
- `cases.customer_id` → `customers.id`
- `cases.invoice_id` → `invoices.id`
- `email_threads.case_id` → `cases.id`

All foreign keys use `CASCADE` delete to maintain referential integrity.

## Database Setup from Scratch

1. Create the PostgreSQL database:
```sql
CREATE DATABASE collections_agent;
```

2. Configure `.env` with the correct `DATABASE_URL`

3. Run migrations:
```bash
python -m alembic upgrade head
```

## Troubleshooting

### Connection refused error
- Ensure PostgreSQL is running
- Verify the database exists
- Check credentials in `.env`

### Migration conflicts
- Check current version: `python -m alembic current`
- View history: `python -m alembic history`
- Resolve conflicts manually or rollback and reapply

### Autogenerate not detecting changes
- Ensure all models are imported in `alembic/env.py`
- Verify `target_metadata = Base.metadata` is set correctly
- Check that models inherit from `Base`
