"""Initial schema with all tables

Revision ID: 001
Revises: 
Create Date: 2024-01-15 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables with indexes and foreign keys."""
    
    # Create enum types
    op.execute("CREATE TYPE account_status_enum AS ENUM ('active', 'suspended', 'closed')")
    op.execute("CREATE TYPE invoice_status_enum AS ENUM ('pending', 'paid', 'overdue', 'disputed')")
    op.execute("CREATE TYPE case_status_enum AS ENUM ('open', 'in_progress', 'escalated', 'resolved', 'closed')")
    
    # Create customers table
    op.create_table(
        'customers',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('phone', sa.String(), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('account_status', sa.Enum('active', 'suspended', 'closed', name='account_status_enum'), 
                  nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_customers_email', 'customers', ['email'], unique=True)
    
    # Create invoices table
    op.create_table(
        'invoices',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('customer_id', sa.String(), nullable=False),
        sa.Column('invoice_number', sa.String(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=False),
        sa.Column('status', sa.Enum('pending', 'paid', 'overdue', 'disputed', name='invoice_status_enum'), 
                  nullable=False, server_default='pending'),
        sa.Column('promise_to_pay_date', sa.Date(), nullable=True),
        sa.Column('promise_updated_at', sa.DateTime(), nullable=True),
        sa.Column('promise_source', sa.String(), nullable=True),
        sa.Column('pdf_path', sa.String(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE')
    )
    op.create_index('ix_invoices_customer_id', 'invoices', ['customer_id'])
    op.create_index('ix_invoices_invoice_number', 'invoices', ['invoice_number'], unique=True)
    
    # Create payments table
    op.create_table(
        'payments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('invoice_id', sa.String(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('payment_date', sa.Date(), nullable=False),
        sa.Column('payment_method', sa.String(), nullable=True),
        sa.Column('reference_number', sa.String(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['invoice_id'], ['invoices.id'], ondelete='CASCADE')
    )
    op.create_index('ix_payments_invoice_id', 'payments', ['invoice_id'])
    
    # Create cases table
    op.create_table(
        'cases',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('customer_id', sa.String(), nullable=False),
        sa.Column('invoice_id', sa.String(), nullable=False),
        sa.Column('status', sa.Enum('open', 'in_progress', 'escalated', 'resolved', 'closed', name='case_status_enum'), 
                  nullable=False, server_default='open'),
        sa.Column('escalation_flag', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('escalation_reason', sa.Text(), nullable=True),
        sa.Column('escalated_at', sa.DateTime(), nullable=True),
        sa.Column('assigned_collector', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['invoice_id'], ['invoices.id'], ondelete='CASCADE')
    )
    op.create_index('ix_cases_customer_id', 'cases', ['customer_id'])
    op.create_index('ix_cases_invoice_id', 'cases', ['invoice_id'])
    op.create_index('ix_cases_escalation_flag', 'cases', ['escalation_flag'])
    
    # Create email_threads table
    op.create_table(
        'email_threads',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('case_id', sa.String(), nullable=False),
        sa.Column('sender', sa.String(), nullable=False),
        sa.Column('subject', sa.String(), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('intent', sa.String(), nullable=True),
        sa.Column('intent_confidence', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('response_body', sa.Text(), nullable=True),
        sa.Column('response_sent_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['case_id'], ['cases.id'], ondelete='CASCADE')
    )
    op.create_index('ix_email_threads_case_id', 'email_threads', ['case_id'])


def downgrade() -> None:
    """Drop all tables and enum types."""
    
    # Drop tables in reverse order (respecting foreign key constraints)
    op.drop_index('ix_email_threads_case_id', table_name='email_threads')
    op.drop_table('email_threads')
    
    op.drop_index('ix_cases_escalation_flag', table_name='cases')
    op.drop_index('ix_cases_invoice_id', table_name='cases')
    op.drop_index('ix_cases_customer_id', table_name='cases')
    op.drop_table('cases')
    
    op.drop_index('ix_payments_invoice_id', table_name='payments')
    op.drop_table('payments')
    
    op.drop_index('ix_invoices_invoice_number', table_name='invoices')
    op.drop_index('ix_invoices_customer_id', table_name='invoices')
    op.drop_table('invoices')
    
    op.drop_index('ix_customers_email', table_name='customers')
    op.drop_table('customers')
    
    # Drop enum types
    op.execute("DROP TYPE IF EXISTS case_status_enum")
    op.execute("DROP TYPE IF EXISTS invoice_status_enum")
    op.execute("DROP TYPE IF EXISTS account_status_enum")
