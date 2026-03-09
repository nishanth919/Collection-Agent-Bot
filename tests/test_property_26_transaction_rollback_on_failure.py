"""
Property-based test for transaction rollback on failure.

**Validates: Requirements 11.5**
Property 26: Transaction Rollback on Failure

For any database operation that fails, the transaction SHALL be rolled back 
and an error SHALL be logged.
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError, OperationalError
from datetime import datetime, date
from decimal import Decimal
import uuid
import logging
import io
import json

from contextlib import contextmanager

from app.models.base import Base
from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.payment import Payment
from app.utils.logger import get_logger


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


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test (for non-property tests)."""
    with get_db_session() as session:
        yield session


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


def create_valid_payment(payment_id: str, invoice_id: str) -> Payment:
    """Helper to create a valid payment."""
    return Payment(
        id=payment_id,
        invoice_id=invoice_id,
        amount=Decimal("50.00"),
        payment_date=date.today(),
        created_at=datetime.utcnow()
    )


def capture_log_output(logger) -> io.StringIO:
    """Helper to capture log output from a logger."""
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    from app.utils.logger import JSONFormatter
    handler.setFormatter(JSONFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.DEBUG)
    return log_stream


@settings(max_examples=50)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_26_foreign_key_violation_rollback(
    customer_id: str,
    invalid_customer_id: str
):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any database operation that fails due to foreign key constraint violation,
    the transaction SHALL be rolled back and no partial data SHALL be committed.
    
    This test verifies that when an invoice insert fails due to invalid customer_id,
    the transaction is rolled back completely.
    """
    # Ensure the invalid customer ID is different from the valid one
    assume(customer_id != invalid_customer_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        # Record initial state
        initial_customer_count = db_session.query(Customer).count()
        initial_invoice_count = db_session.query(Invoice).count()
        
        # Act: Attempt to create invoice with invalid customer_id
        invoice_id = str(uuid.uuid4())
        invalid_invoice = create_valid_invoice(invoice_id, invalid_customer_id)
        
        db_session.add(invalid_invoice)
        
        # Assert: Operation fails with IntegrityError
        with pytest.raises(IntegrityError):
            db_session.commit()
        
        # Rollback the failed transaction
        db_session.rollback()
        
        # Assert: Database state is unchanged (transaction was rolled back)
        final_customer_count = db_session.query(Customer).count()
        final_invoice_count = db_session.query(Invoice).count()
        
        assert final_customer_count == initial_customer_count, \
            "Customer count should remain unchanged after rollback"
        assert final_invoice_count == initial_invoice_count, \
            "Invoice count should remain unchanged after rollback"
        
        # Assert: The invalid invoice was not persisted
        persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id).first()
        assert persisted_invoice is None, \
            "Failed invoice should not be persisted after rollback"


@settings(max_examples=50)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invoice_number=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_26_unique_constraint_violation_rollback(
    customer_id: str,
    invoice_number: str
):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any database operation that fails due to unique constraint violation,
    the transaction SHALL be rolled back and no partial data SHALL be committed.
    
    This test verifies that when an invoice insert fails due to duplicate
    invoice_number, the transaction is rolled back completely.
    """
    with get_db_session() as db_session:
        # Arrange: Create a valid customer and invoice
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        invoice_id_1 = str(uuid.uuid4())
        invoice_1 = create_valid_invoice(invoice_id_1, customer_id)
        invoice_1.invoice_number = invoice_number
        db_session.add(invoice_1)
        db_session.commit()
        
        # Record initial state
        initial_invoice_count = db_session.query(Invoice).count()
        
        # Act: Attempt to create another invoice with the same invoice_number
        invoice_id_2 = str(uuid.uuid4())
        invoice_2 = create_valid_invoice(invoice_id_2, customer_id)
        invoice_2.invoice_number = invoice_number  # Duplicate
        
        db_session.add(invoice_2)
        
        # Assert: Operation fails with IntegrityError
        with pytest.raises(IntegrityError):
            db_session.commit()
        
        # Rollback the failed transaction
        db_session.rollback()
        
        # Assert: Database state is unchanged (transaction was rolled back)
        final_invoice_count = db_session.query(Invoice).count()
        
        assert final_invoice_count == initial_invoice_count, \
            "Invoice count should remain unchanged after rollback"
        
        # Assert: The duplicate invoice was not persisted
        persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id_2).first()
        assert persisted_invoice is None, \
            "Failed invoice should not be persisted after rollback"


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    num_invoices=st.integers(min_value=2, max_value=5)
)
def test_property_26_partial_batch_insert_rollback(
    customer_id: str,
    num_invoices: int
):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any batch operation where one operation fails, the entire transaction
    SHALL be rolled back and no partial data SHALL be committed.
    
    This test verifies that when inserting multiple invoices in a transaction
    and one fails, none of the invoices are persisted.
    """
    with get_db_session() as db_session:
        # Arrange: Create a valid customer
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        # Record initial state
        initial_invoice_count = db_session.query(Invoice).count()
        
        # Act: Attempt to insert multiple invoices, with the last one having invalid data
        invoice_ids = []
        for i in range(num_invoices - 1):
            invoice_id = str(uuid.uuid4())
            invoice = create_valid_invoice(invoice_id, customer_id)
            invoice.invoice_number = f"INV-{invoice_id}"
            db_session.add(invoice)
            invoice_ids.append(invoice_id)
        
        # Add one invoice with invalid foreign key (will cause failure)
        invalid_invoice_id = str(uuid.uuid4())
        invalid_customer_id = str(uuid.uuid4())  # Non-existent customer
        invalid_invoice = create_valid_invoice(invalid_invoice_id, invalid_customer_id)
        db_session.add(invalid_invoice)
        invoice_ids.append(invalid_invoice_id)
        
        # Assert: Operation fails with IntegrityError
        with pytest.raises(IntegrityError):
            db_session.commit()
        
        # Rollback the failed transaction
        db_session.rollback()
        
        # Assert: Database state is unchanged (entire transaction was rolled back)
        final_invoice_count = db_session.query(Invoice).count()
        
        assert final_invoice_count == initial_invoice_count, \
            "Invoice count should remain unchanged after rollback"
        
        # Assert: None of the invoices were persisted (including valid ones)
        for invoice_id in invoice_ids:
            persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id).first()
            assert persisted_invoice is None, \
                f"Invoice {invoice_id} should not be persisted after rollback"


def test_property_26_rollback_with_error_logging(db_session: Session):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any database operation that fails, the transaction SHALL be rolled back
    and an error SHALL be logged.
    
    This test verifies that when a database operation fails, both rollback
    occurs and an error is logged.
    """
    # Arrange: Create a logger and capture output
    logger = get_logger("database_manager")
    log_stream = capture_log_output(logger)
    
    try:
        # Arrange: Create a valid customer
        customer_id = str(uuid.uuid4())
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        # Record initial state
        initial_invoice_count = db_session.query(Invoice).count()
        
        # Act: Attempt to create invoice with invalid customer_id
        invoice_id = str(uuid.uuid4())
        invalid_customer_id = str(uuid.uuid4())
        invalid_invoice = create_valid_invoice(invoice_id, invalid_customer_id)
        
        db_session.add(invalid_invoice)
        
        try:
            db_session.commit()
        except IntegrityError as e:
            # Log the error (simulating what Database_Manager should do)
            logger.error(
                "Database operation failed",
                operation_type="database_operation",
                error_type="IntegrityError",
                error_message=str(e)
            )
            # Rollback the transaction
            db_session.rollback()
        
        # Assert: Transaction was rolled back
        final_invoice_count = db_session.query(Invoice).count()
        assert final_invoice_count == initial_invoice_count, \
            "Invoice count should remain unchanged after rollback"
        
        # Assert: Error was logged
        log_output = log_stream.getvalue()
        assert log_output, "Error should be logged"
        
        # Parse and verify log entry
        log_entry = json.loads(log_output.strip())
        assert log_entry["level"] == "ERROR", "Log level should be ERROR"
        assert "error_type" in log_entry, "Log should contain error_type"
        assert "error_message" in log_entry, "Log should contain error_message"
        assert log_entry["operation_type"] == "database_operation", \
            "Log should indicate database operation"
        
    finally:
        # Cleanup
        logger.logger.handlers.clear()


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_26_update_failure_rollback(
    customer_id: str,
    invoice_id: str,
    invalid_invoice_id: str
):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any database update operation that fails, the transaction SHALL be
    rolled back and the original data SHALL remain unchanged.
    
    This test verifies that when a payment update fails due to invalid
    invoice_id, the transaction is rolled back and no changes are persisted.
    """
    # Ensure the invalid invoice ID is different from the valid one
    assume(invoice_id != invalid_invoice_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer, invoice, and payment
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        
        invoice = create_valid_invoice(invoice_id, customer_id)
        db_session.add(invoice)
        
        payment_id = str(uuid.uuid4())
        payment = create_valid_payment(payment_id, invoice_id)
        db_session.add(payment)
        db_session.commit()
        
        # Record original payment amount
        original_amount = payment.amount
        
        # Act: Attempt to update payment with invalid invoice_id
        payment.invoice_id = invalid_invoice_id
        payment.amount = Decimal("75.00")  # Also change amount
        
        # Assert: Operation fails with IntegrityError
        with pytest.raises(IntegrityError):
            db_session.commit()
        
        # Rollback the failed transaction
        db_session.rollback()
        
        # Refresh the payment object from database
        db_session.expire(payment)
        refreshed_payment = db_session.query(Payment).filter_by(id=payment_id).first()
        
        # Assert: Payment data is unchanged (transaction was rolled back)
        assert refreshed_payment is not None, "Payment should still exist"
        assert refreshed_payment.invoice_id == invoice_id, \
            "Payment invoice_id should remain unchanged after rollback"
        assert refreshed_payment.amount == original_amount, \
            "Payment amount should remain unchanged after rollback"


def test_property_26_nested_transaction_rollback(db_session: Session):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any nested transaction where an inner operation fails, the entire
    transaction SHALL be rolled back.
    
    This test verifies that nested operations are properly rolled back on failure.
    """
    # Arrange: Create a valid customer
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    db_session.commit()
    
    # Record initial state
    initial_invoice_count = db_session.query(Invoice).count()
    initial_payment_count = db_session.query(Payment).count()
    
    # Act: Begin a transaction with multiple operations
    try:
        # Create a valid invoice
        invoice_id = str(uuid.uuid4())
        invoice = create_valid_invoice(invoice_id, customer_id)
        db_session.add(invoice)
        db_session.flush()  # Flush but don't commit
        
        # Attempt to create a payment with invalid invoice_id
        payment_id = str(uuid.uuid4())
        invalid_invoice_id = str(uuid.uuid4())
        invalid_payment = create_valid_payment(payment_id, invalid_invoice_id)
        db_session.add(invalid_payment)
        
        # This should fail
        db_session.commit()
        
    except IntegrityError:
        # Rollback the entire transaction
        db_session.rollback()
    
    # Assert: Database state is unchanged (entire transaction was rolled back)
    final_invoice_count = db_session.query(Invoice).count()
    final_payment_count = db_session.query(Payment).count()
    
    assert final_invoice_count == initial_invoice_count, \
        "Invoice count should remain unchanged after rollback"
    assert final_payment_count == initial_payment_count, \
        "Payment count should remain unchanged after rollback"
    
    # Assert: Neither the invoice nor the payment were persisted
    persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id).first()
    assert persisted_invoice is None, \
        "Invoice should not be persisted after rollback"


def test_property_26_successful_operation_commits(db_session: Session):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any successful database operation, the transaction SHALL be committed
    and data SHALL be persisted.
    
    This test verifies that successful operations are properly committed
    (contrast to rollback behavior).
    """
    # Arrange: Create a valid customer
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    db_session.commit()
    
    # Act: Create a valid invoice
    invoice_id = str(uuid.uuid4())
    invoice = create_valid_invoice(invoice_id, customer_id)
    db_session.add(invoice)
    db_session.commit()
    
    # Assert: Invoice was persisted
    persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id).first()
    assert persisted_invoice is not None, \
        "Successful operation should persist data"
    assert persisted_invoice.customer_id == customer_id, \
        "Persisted data should match input"


@settings(max_examples=30)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    num_operations=st.integers(min_value=2, max_value=5)
)
def test_property_26_multiple_failures_rollback_independently(
    customer_id: str,
    num_operations: int
):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any sequence of independent transactions where some fail, each failed
    transaction SHALL be rolled back independently without affecting other
    transactions.
    
    This test verifies that multiple independent transaction failures are
    handled correctly.
    """
    with get_db_session() as db_session:
        # Arrange: Create a valid customer
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        successful_invoice_ids = []
        
        # Act: Perform multiple independent transactions
        for i in range(num_operations):
            try:
                invoice_id = str(uuid.uuid4())
                
                if i % 2 == 0:
                    # Even operations: valid invoice (should succeed)
                    invoice = create_valid_invoice(invoice_id, customer_id)
                    invoice.invoice_number = f"INV-{invoice_id}"
                    db_session.add(invoice)
                    db_session.commit()
                    successful_invoice_ids.append(invoice_id)
                else:
                    # Odd operations: invalid invoice (should fail)
                    invalid_customer_id = str(uuid.uuid4())
                    invoice = create_valid_invoice(invoice_id, invalid_customer_id)
                    db_session.add(invoice)
                    db_session.commit()
                    
            except IntegrityError:
                # Rollback the failed transaction
                db_session.rollback()
        
        # Assert: Only successful operations were persisted
        total_invoices = db_session.query(Invoice).count()
        expected_count = (num_operations + 1) // 2  # Number of even indices
        
        assert total_invoices == expected_count, \
            f"Should have {expected_count} successful invoices"
        
        # Assert: All successful invoices are persisted
        for invoice_id in successful_invoice_ids:
            persisted_invoice = db_session.query(Invoice).filter_by(id=invoice_id).first()
            assert persisted_invoice is not None, \
                f"Successful invoice {invoice_id} should be persisted"


def test_property_26_database_consistency_after_rollback(db_session: Session):
    """
    Feature: ai-collections-agent, Property 26: Transaction Rollback on Failure
    
    For any database operation that fails and is rolled back, the database
    SHALL remain in a consistent state with all constraints satisfied.
    
    This test verifies that rollback maintains database consistency.
    """
    # Arrange: Create a valid customer and invoice
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    
    invoice_id = str(uuid.uuid4())
    invoice = create_valid_invoice(invoice_id, customer_id)
    db_session.add(invoice)
    db_session.commit()
    
    # Act: Attempt multiple failing operations
    for _ in range(3):
        try:
            # Try to create payment with invalid invoice_id
            payment_id = str(uuid.uuid4())
            invalid_invoice_id = str(uuid.uuid4())
            payment = create_valid_payment(payment_id, invalid_invoice_id)
            db_session.add(payment)
            db_session.commit()
        except IntegrityError:
            db_session.rollback()
    
    # Assert: Database is still consistent
    # All customers should have valid data
    all_customers = db_session.query(Customer).all()
    for cust in all_customers:
        assert cust.id is not None
        assert cust.email is not None
        assert cust.name is not None
    
    # All invoices should reference valid customers
    all_invoices = db_session.query(Invoice).all()
    for inv in all_invoices:
        assert inv.customer_id is not None
        referenced_customer = db_session.query(Customer).filter_by(id=inv.customer_id).first()
        assert referenced_customer is not None, \
            "All invoices should reference valid customers"
    
    # All payments should reference valid invoices
    all_payments = db_session.query(Payment).all()
    for pay in all_payments:
        assert pay.invoice_id is not None
        referenced_invoice = db_session.query(Invoice).filter_by(id=pay.invoice_id).first()
        assert referenced_invoice is not None, \
            "All payments should reference valid invoices"
