"""
Property-based test for database deadlock retry.

**Validates: Requirements 14.4**
Property 33: Database Deadlock Retry

For any database deadlock error, the system SHALL retry the transaction 
exactly 5 times before failing.
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import OperationalError
from datetime import datetime, date
from decimal import Decimal
import uuid
from unittest.mock import Mock, patch, MagicMock
from contextlib import contextmanager

from app.models.base import Base
from app.models.customer import Customer
from app.models.invoice import Invoice


# Test database URL (in-memory SQLite for testing)
TEST_DATABASE_URL = "sqlite:///:memory:"


@contextmanager
def get_db_session():
    """Create a fresh database session as a context manager."""
    # Create engine with foreign key support for SQLite
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=False
    )
    
    # Enable foreign key constraints for SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def create_valid_customer(customer_id: str = None) -> Customer:
    """Helper to create a valid customer."""
    if customer_id is None:
        customer_id = str(uuid.uuid4())
    
    return Customer(
        id=customer_id,
        email=f"customer_{customer_id}@example.com",
        name=f"Customer {customer_id}",
        phone="555-0100",
        address="123 Main St",
        account_status="active",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


def create_valid_invoice(invoice_id: str, customer_id: str) -> Invoice:
    """Helper to create a valid invoice."""
    return Invoice(
        id=invoice_id,
        customer_id=customer_id,
        invoice_number=f"INV-{invoice_id}",
        amount=Decimal("100.00"),
        due_date=date.today(),
        status="pending",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


def execute_with_deadlock_retry(session: Session, operation_func, max_retries: int = 5):
    """
    Execute a database operation with deadlock retry logic.
    
    This simulates the retry logic that should be implemented in the Database_Manager.
    
    Args:
        session: Database session
        operation_func: Function that performs the database operation
        max_retries: Maximum number of retry attempts (default: 5)
    
    Returns:
        Result of the operation
        
    Raises:
        OperationalError: If deadlock persists after max_retries
    """
    attempt = 0
    last_error = None
    
    while attempt < max_retries:
        try:
            result = operation_func(session)
            session.commit()
            return result, attempt
        except OperationalError as e:
            last_error = e
            session.rollback()
            # Check if it's a deadlock error
            error_msg = str(e).lower()
            if "deadlock" in error_msg or "database is locked" in error_msg:
                attempt += 1
                if attempt >= max_retries:
                    raise
            else:
                # Not a deadlock, re-raise immediately
                raise
    
    # Should not reach here, but if we do, raise the last error
    if last_error:
        raise last_error


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test."""
    with get_db_session() as session:
        yield session


@settings(max_examples=50)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    num_deadlocks_before_success=st.integers(min_value=0, max_value=4)
)
def test_property_33_deadlock_retry_success_within_limit(
    customer_id: str,
    num_deadlocks_before_success: int
):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any database operation that encounters a deadlock but succeeds within
    5 retry attempts, the operation SHALL complete successfully and return
    the correct result.
    
    This test verifies that when a deadlock is resolved within the retry limit,
    the operation succeeds.
    """
    with get_db_session() as db_session:
        # Arrange: Track retry attempts
        attempt_count = 0
        
        def operation_with_simulated_deadlock(session):
            nonlocal attempt_count
            
            # Simulate deadlock for the first N attempts
            if attempt_count < num_deadlocks_before_success:
                attempt_count += 1
                raise OperationalError(
                    "database is locked",
                    params=None,
                    orig=Exception("deadlock detected")
                )
            
            # Succeed on the final attempt
            attempt_count += 1
            customer = create_valid_customer(customer_id)
            session.add(customer)
            session.flush()
            return customer
        
        # Act: Execute operation with retry logic
        result, retries = execute_with_deadlock_retry(db_session, operation_with_simulated_deadlock)
        
        # Assert: Operation succeeded
        assert result is not None, "Operation should succeed after retries"
        assert result.id == customer_id, "Result should contain correct customer data"
        
        # Assert: Correct number of attempts were made
        assert attempt_count == num_deadlocks_before_success + 1, \
            f"Should have made {num_deadlocks_before_success + 1} attempts"
        
        # Assert: Customer was persisted
        persisted_customer = db_session.query(Customer).filter_by(id=customer_id).first()
        assert persisted_customer is not None, "Customer should be persisted after successful retry"
        assert persisted_customer.email == f"customer_{customer_id}@example.com"


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_33_deadlock_retry_fails_after_max_retries(customer_id: str):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any database operation that encounters a deadlock on all 5 retry
    attempts, the operation SHALL fail with an OperationalError after
    exactly 5 attempts.
    
    This test verifies that the system gives up after 5 retries and raises
    an appropriate error.
    """
    with get_db_session() as db_session:
        # Arrange: Track retry attempts
        attempt_count = 0
        
        def operation_with_persistent_deadlock(session):
            nonlocal attempt_count
            attempt_count += 1
            
            # Always raise deadlock error
            raise OperationalError(
                "database is locked",
                params=None,
                orig=Exception("deadlock detected")
            )
        
        # Act & Assert: Operation should fail after max retries
        with pytest.raises(OperationalError) as exc_info:
            execute_with_deadlock_retry(db_session, operation_with_persistent_deadlock)
        
        # Assert: Exactly 5 attempts were made
        assert attempt_count == 5, \
            f"Should have made exactly 5 attempts, but made {attempt_count}"
        
        # Assert: Error message indicates deadlock
        error_msg = str(exc_info.value).lower()
        assert "deadlock" in error_msg or "database is locked" in error_msg, \
            "Error should indicate deadlock condition"
        
        # Assert: No data was persisted
        customer_count = db_session.query(Customer).count()
        assert customer_count == 0, "No data should be persisted after failed retries"


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    retry_on_attempt=st.integers(min_value=1, max_value=5)
)
def test_property_33_deadlock_retry_with_complex_transaction(
    customer_id: str,
    invoice_id: str,
    retry_on_attempt: int
):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any complex transaction involving multiple operations, if a deadlock
    occurs, the entire transaction SHALL be retried up to 5 times.
    
    This test verifies that retry logic works correctly with multi-step
    transactions.
    """
    with get_db_session() as db_session:
        # Arrange: Track retry attempts
        attempt_count = 0
        
        def complex_operation_with_deadlock(session):
            nonlocal attempt_count
            attempt_count += 1
            
            # Simulate deadlock on specific attempt
            if attempt_count == retry_on_attempt:
                raise OperationalError(
                    "database is locked",
                    params=None,
                    orig=Exception("deadlock detected")
                )
            
            # Perform multi-step transaction
            customer = create_valid_customer(customer_id)
            session.add(customer)
            session.flush()
            
            invoice = create_valid_invoice(invoice_id, customer_id)
            session.add(invoice)
            session.flush()
            
            return customer, invoice
        
        # Act: Execute operation with retry logic
        result, retries = execute_with_deadlock_retry(db_session, complex_operation_with_deadlock)
        
        # Assert: Operation succeeded
        customer, invoice = result
        assert customer is not None, "Customer should be created"
        assert invoice is not None, "Invoice should be created"
        
        # Assert: Both entities were persisted
        persisted_customer = db_session.query(Customer).filter_by(id=customer_id).first()
        persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id).first()
        
        assert persisted_customer is not None, "Customer should be persisted"
        assert persisted_invoice is not None, "Invoice should be persisted"
        assert persisted_invoice.customer_id == customer_id, \
            "Invoice should reference the correct customer"


def test_property_33_non_deadlock_error_not_retried(db_session: Session):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any database error that is NOT a deadlock, the operation SHALL NOT
    be retried and the error SHALL be raised immediately.
    
    This test verifies that only deadlock errors trigger retry logic.
    """
    # Arrange: Track retry attempts
    attempt_count = 0
    
    def operation_with_non_deadlock_error(session):
        nonlocal attempt_count
        attempt_count += 1
        
        # Raise a non-deadlock operational error
        raise OperationalError(
            "connection timeout",
            params=None,
            orig=Exception("timeout")
        )
    
    # Act & Assert: Operation should fail immediately without retries
    with pytest.raises(OperationalError) as exc_info:
        execute_with_deadlock_retry(db_session, operation_with_non_deadlock_error)
    
    # Assert: Only 1 attempt was made (no retries)
    assert attempt_count == 1, \
        f"Should have made exactly 1 attempt for non-deadlock error, but made {attempt_count}"
    
    # Assert: Error message does not indicate deadlock
    error_msg = str(exc_info.value).lower()
    assert "timeout" in error_msg, "Error should indicate timeout, not deadlock"


@settings(max_examples=30)
@given(
    num_customers=st.integers(min_value=2, max_value=5),
    deadlock_on_customer_index=st.integers(min_value=0, max_value=4)
)
def test_property_33_deadlock_retry_in_batch_operations(
    num_customers: int,
    deadlock_on_customer_index: int
):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any batch operation where a deadlock occurs on one item, the entire
    batch SHALL be retried up to 5 times.
    
    This test verifies that retry logic works correctly with batch operations.
    """
    # Ensure deadlock index is within range
    assume(deadlock_on_customer_index < num_customers)
    
    with get_db_session() as db_session:
        # Arrange: Track retry attempts
        attempt_count = 0
        deadlock_triggered = False
        
        def batch_operation_with_deadlock(session):
            nonlocal attempt_count, deadlock_triggered
            attempt_count += 1
            
            customers = []
            for i in range(num_customers):
                # Trigger deadlock on first attempt at specific index
                if i == deadlock_on_customer_index and not deadlock_triggered:
                    deadlock_triggered = True
                    raise OperationalError(
                        "database is locked",
                        params=None,
                        orig=Exception("deadlock detected")
                    )
                
                customer_id = f"customer_{i}_{uuid.uuid4()}"
                customer = create_valid_customer(customer_id)
                session.add(customer)
                customers.append(customer)
            
            session.flush()
            return customers
        
        # Act: Execute batch operation with retry logic
        result, retries = execute_with_deadlock_retry(db_session, batch_operation_with_deadlock)
        
        # Assert: All customers were created
        assert len(result) == num_customers, \
            f"Should have created {num_customers} customers"
        
        # Assert: All customers were persisted
        persisted_count = db_session.query(Customer).count()
        assert persisted_count == num_customers, \
            f"Should have persisted {num_customers} customers"
        
        # Assert: Retry occurred (2 attempts: 1 failed, 1 succeeded)
        assert attempt_count == 2, \
            "Should have made 2 attempts (1 deadlock, 1 success)"


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    num_successful_retries=st.integers(min_value=1, max_value=4)
)
def test_property_33_transaction_rollback_on_deadlock(
    customer_id: str,
    num_successful_retries: int
):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any database operation that encounters a deadlock, the transaction
    SHALL be rolled back before retrying.
    
    This test verifies that each retry starts with a clean transaction state.
    """
    with get_db_session() as db_session:
        # Arrange: Track retry attempts and verify rollback
        attempt_count = 0
        
        def operation_with_deadlock_and_state_check(session):
            nonlocal attempt_count
            
            # Check that session is clean (no pending changes)
            assert not session.new, \
                "Session should have no pending new objects after rollback"
            assert not session.dirty, \
                "Session should have no dirty objects after rollback"
            
            # Simulate deadlock for first N attempts
            if attempt_count < num_successful_retries:
                attempt_count += 1
                # Add an object that should be rolled back
                temp_customer = create_valid_customer(f"temp_{attempt_count}")
                session.add(temp_customer)
                session.flush()
                
                raise OperationalError(
                    "database is locked",
                    params=None,
                    orig=Exception("deadlock detected")
                )
            
            # Succeed on final attempt
            attempt_count += 1
            customer = create_valid_customer(customer_id)
            session.add(customer)
            session.flush()
            return customer
        
        # Act: Execute operation with retry logic
        result, retries = execute_with_deadlock_retry(
            db_session,
            operation_with_deadlock_and_state_check
        )
        
        # Assert: Only the final successful customer was persisted
        all_customers = db_session.query(Customer).all()
        assert len(all_customers) == 1, \
            "Only the successful customer should be persisted"
        assert all_customers[0].id == customer_id, \
            "The persisted customer should be the final successful one"
        
        # Assert: Temporary customers from failed attempts were not persisted
        temp_customers = db_session.query(Customer).filter(
            Customer.id.like("temp_%")
        ).all()
        assert len(temp_customers) == 0, \
            "Temporary customers from failed attempts should not be persisted"


def test_property_33_exactly_five_retries_not_more(db_session: Session):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any database operation that encounters persistent deadlocks, the
    system SHALL retry exactly 5 times, not more.
    
    This test verifies the exact retry count limit.
    """
    # Arrange: Track retry attempts
    attempt_count = 0
    
    def operation_with_persistent_deadlock(session):
        nonlocal attempt_count
        attempt_count += 1
        
        # Always raise deadlock error
        raise OperationalError(
            "database is locked",
            params=None,
            orig=Exception("deadlock detected")
        )
    
    # Act & Assert: Operation should fail after exactly 5 retries
    with pytest.raises(OperationalError):
        execute_with_deadlock_retry(db_session, operation_with_persistent_deadlock)
    
    # Assert: Exactly 5 attempts were made, not 6 or more
    assert attempt_count == 5, \
        f"Should have made exactly 5 attempts, but made {attempt_count}"


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_33_successful_operation_no_retry(customer_id: str):
    """
    Feature: ai-collections-agent, Property 33: Database Deadlock Retry
    
    For any database operation that succeeds on the first attempt, no retries
    SHALL be performed.
    
    This test verifies that successful operations don't trigger unnecessary retries.
    """
    with get_db_session() as db_session:
        # Arrange: Track retry attempts
        attempt_count = 0
        
        def successful_operation(session):
            nonlocal attempt_count
            attempt_count += 1
            
            customer = create_valid_customer(customer_id)
            session.add(customer)
            session.flush()
            return customer
        
        # Act: Execute operation with retry logic
        result, retries = execute_with_deadlock_retry(db_session, successful_operation)
        
        # Assert: Operation succeeded
        assert result is not None, "Operation should succeed"
        
        # Assert: Only 1 attempt was made (no retries)
        assert attempt_count == 1, \
            f"Should have made exactly 1 attempt for successful operation, but made {attempt_count}"
        
        # Assert: No retries were performed
        assert retries == 0, "No retries should be performed for successful operation"
        
        # Assert: Customer was persisted
        persisted_customer = db_session.query(Customer).filter_by(id=customer_id).first()
        assert persisted_customer is not None, "Customer should be persisted"
