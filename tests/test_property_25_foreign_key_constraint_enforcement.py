"""
Property-based test for foreign key constraint enforcement.

**Validates: Requirements 11.3**
Property 25: Foreign Key Constraint Enforcement

For any database insert or update operation, invalid foreign key references 
SHALL be rejected by the database.
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime, date
from decimal import Decimal
import uuid

from contextlib import contextmanager

from app.models.base import Base
from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.payment import Payment
from app.models.case import Case
from app.models.email_thread import EmailThread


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


def create_valid_case(case_id: str, customer_id: str, invoice_id: str) -> Case:
    """Helper to create a valid case."""
    return Case(
        id=case_id,
        customer_id=customer_id,
        invoice_id=invoice_id,
        status="open",
        escalation_flag=False,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


def create_valid_email_thread(thread_id: str, case_id: str) -> EmailThread:
    """Helper to create a valid email thread."""
    return EmailThread(
        id=thread_id,
        case_id=case_id,
        sender="customer@example.com",
        subject="Test Subject",
        body="Test body",
        created_at=datetime.utcnow()
    )


@settings(max_examples=50)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_25_invoice_invalid_customer_fk_rejected(
    customer_id: str,
    invalid_customer_id: str
):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For any invoice insert with a non-existent customer_id foreign key,
    the database SHALL reject the operation with an IntegrityError.
    
    This test verifies that invoices cannot reference non-existent customers.
    """
    # Ensure the invalid customer ID is different from the valid one
    assume(customer_id != invalid_customer_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        # Act & Assert: Attempt to create invoice with invalid customer_id
        invoice_id = str(uuid.uuid4())
        invalid_invoice = create_valid_invoice(invoice_id, invalid_customer_id)
        
        db_session.add(invalid_invoice)
        
        with pytest.raises(IntegrityError) as exc_info:
            db_session.commit()
        
        # Verify the error is related to foreign key constraint
        error_message = str(exc_info.value).lower()
        assert "foreign key" in error_message or "constraint" in error_message, \
            "Error should indicate foreign key constraint violation"
        
        # Rollback the failed transaction
        db_session.rollback()


@settings(max_examples=50)
@given(
    invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_25_payment_invalid_invoice_fk_rejected(
    invoice_id: str,
    invalid_invoice_id: str
):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For any payment insert with a non-existent invoice_id foreign key,
    the database SHALL reject the operation with an IntegrityError.
    
    This test verifies that payments cannot reference non-existent invoices.
    """
    # Ensure the invalid invoice ID is different from the valid one
    assume(invoice_id != invalid_invoice_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer and invoice
        customer_id = str(uuid.uuid4())
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        
        invoice = create_valid_invoice(invoice_id, customer_id)
        db_session.add(invoice)
        db_session.commit()
        
        # Act & Assert: Attempt to create payment with invalid invoice_id
        payment_id = str(uuid.uuid4())
        invalid_payment = create_valid_payment(payment_id, invalid_invoice_id)
        
        db_session.add(invalid_payment)
        
        with pytest.raises(IntegrityError) as exc_info:
            db_session.commit()
        
        # Verify the error is related to foreign key constraint
        error_message = str(exc_info.value).lower()
        assert "foreign key" in error_message or "constraint" in error_message, \
            "Error should indicate foreign key constraint violation"
        
        # Rollback the failed transaction
        db_session.rollback()


@settings(max_examples=50)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_25_case_invalid_customer_fk_rejected(
    customer_id: str,
    invoice_id: str,
    invalid_customer_id: str
):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For any case insert with a non-existent customer_id foreign key,
    the database SHALL reject the operation with an IntegrityError.
    
    This test verifies that cases cannot reference non-existent customers.
    """
    # Ensure the invalid customer ID is different from the valid one
    assume(customer_id != invalid_customer_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer and invoice
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        
        invoice = create_valid_invoice(invoice_id, customer_id)
        db_session.add(invoice)
        db_session.commit()
        
        # Act & Assert: Attempt to create case with invalid customer_id
        case_id = str(uuid.uuid4())
        invalid_case = create_valid_case(case_id, invalid_customer_id, invoice_id)
        
        db_session.add(invalid_case)
        
        with pytest.raises(IntegrityError) as exc_info:
            db_session.commit()
        
        # Verify the error is related to foreign key constraint
        error_message = str(exc_info.value).lower()
        assert "foreign key" in error_message or "constraint" in error_message, \
            "Error should indicate foreign key constraint violation"
        
        # Rollback the failed transaction
        db_session.rollback()


@settings(max_examples=50)
@given(
    customer_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_invoice_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_25_case_invalid_invoice_fk_rejected(
    customer_id: str,
    invoice_id: str,
    invalid_invoice_id: str
):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For any case insert with a non-existent invoice_id foreign key,
    the database SHALL reject the operation with an IntegrityError.
    
    This test verifies that cases cannot reference non-existent invoices.
    """
    # Ensure the invalid invoice ID is different from the valid one
    assume(invoice_id != invalid_invoice_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer and invoice
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        
        invoice = create_valid_invoice(invoice_id, customer_id)
        db_session.add(invoice)
        db_session.commit()
        
        # Act & Assert: Attempt to create case with invalid invoice_id
        case_id = str(uuid.uuid4())
        invalid_case = create_valid_case(case_id, customer_id, invalid_invoice_id)
        
        db_session.add(invalid_case)
        
        with pytest.raises(IntegrityError) as exc_info:
            db_session.commit()
        
        # Verify the error is related to foreign key constraint
        error_message = str(exc_info.value).lower()
        assert "foreign key" in error_message or "constraint" in error_message, \
            "Error should indicate foreign key constraint violation"
        
        # Rollback the failed transaction
        db_session.rollback()


@settings(max_examples=50)
@given(
    case_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))),
    invalid_case_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")))
)
def test_property_25_email_thread_invalid_case_fk_rejected(
    case_id: str,
    invalid_case_id: str
):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For any email_thread insert with a non-existent case_id foreign key,
    the database SHALL reject the operation with an IntegrityError.
    
    This test verifies that email threads cannot reference non-existent cases.
    """
    # Ensure the invalid case ID is different from the valid one
    assume(case_id != invalid_case_id)
    
    with get_db_session() as db_session:
        # Arrange: Create a valid customer, invoice, and case
        customer_id = str(uuid.uuid4())
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        
        invoice_id = str(uuid.uuid4())
        invoice = create_valid_invoice(invoice_id, customer_id)
        db_session.add(invoice)
        
        case = create_valid_case(case_id, customer_id, invoice_id)
        db_session.add(case)
        db_session.commit()
        
        # Act & Assert: Attempt to create email thread with invalid case_id
        thread_id = str(uuid.uuid4())
        invalid_thread = create_valid_email_thread(thread_id, invalid_case_id)
        
        db_session.add(invalid_thread)
        
        with pytest.raises(IntegrityError) as exc_info:
            db_session.commit()
        
        # Verify the error is related to foreign key constraint
        error_message = str(exc_info.value).lower()
        assert "foreign key" in error_message or "constraint" in error_message, \
            "Error should indicate foreign key constraint violation"
        
        # Rollback the failed transaction
        db_session.rollback()


def test_property_25_valid_foreign_keys_accepted(db_session: Session):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    When all foreign key references are valid, the database SHALL accept
    the insert operations successfully.
    
    This test verifies that valid foreign key relationships work correctly.
    """
    # Arrange & Act: Create a complete valid hierarchy
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    db_session.commit()
    
    invoice_id = str(uuid.uuid4())
    invoice = create_valid_invoice(invoice_id, customer_id)
    db_session.add(invoice)
    db_session.commit()
    
    payment_id = str(uuid.uuid4())
    payment = create_valid_payment(payment_id, invoice_id)
    db_session.add(payment)
    db_session.commit()
    
    case_id = str(uuid.uuid4())
    case = create_valid_case(case_id, customer_id, invoice_id)
    db_session.add(case)
    db_session.commit()
    
    thread_id = str(uuid.uuid4())
    thread = create_valid_email_thread(thread_id, case_id)
    db_session.add(thread)
    db_session.commit()
    
    # Assert: All records were created successfully
    assert db_session.query(Customer).filter_by(id=customer_id).first() is not None
    assert db_session.query(Invoice).filter_by(id=invoice_id).first() is not None
    assert db_session.query(Payment).filter_by(id=payment_id).first() is not None
    assert db_session.query(Case).filter_by(id=case_id).first() is not None
    assert db_session.query(EmailThread).filter_by(id=thread_id).first() is not None


def test_property_25_cascade_delete_behavior(db_session: Session):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    When a parent record is deleted, the cascade behavior SHALL be enforced
    according to the relationship definitions.
    
    This test verifies that cascade deletes work correctly for the defined
    relationships.
    """
    # Arrange: Create a complete valid hierarchy
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    db_session.commit()
    
    invoice_id = str(uuid.uuid4())
    invoice = create_valid_invoice(invoice_id, customer_id)
    db_session.add(invoice)
    db_session.commit()
    
    payment_id = str(uuid.uuid4())
    payment = create_valid_payment(payment_id, invoice_id)
    db_session.add(payment)
    db_session.commit()
    
    case_id = str(uuid.uuid4())
    case = create_valid_case(case_id, customer_id, invoice_id)
    db_session.add(case)
    db_session.commit()
    
    thread_id = str(uuid.uuid4())
    thread = create_valid_email_thread(thread_id, case_id)
    db_session.add(thread)
    db_session.commit()
    
    # Act: Delete the customer (should cascade to invoices and cases)
    db_session.delete(customer)
    db_session.commit()
    
    # Assert: Customer and related records are deleted
    assert db_session.query(Customer).filter_by(id=customer_id).first() is None
    assert db_session.query(Invoice).filter_by(id=invoice_id).first() is None
    assert db_session.query(Payment).filter_by(id=payment_id).first() is None
    assert db_session.query(Case).filter_by(id=case_id).first() is None
    assert db_session.query(EmailThread).filter_by(id=thread_id).first() is None


@settings(max_examples=30)
@given(
    num_invoices=st.integers(min_value=1, max_value=5),
    num_payments_per_invoice=st.integers(min_value=1, max_value=3)
)
def test_property_25_multiple_children_with_same_parent(
    num_invoices: int,
    num_payments_per_invoice: int
):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    Multiple child records SHALL be able to reference the same parent record
    through foreign keys.
    
    This test verifies that one-to-many relationships work correctly.
    """
    with get_db_session() as db_session:
        # Arrange: Create a customer
        customer_id = str(uuid.uuid4())
        customer = create_valid_customer(customer_id)
        db_session.add(customer)
        db_session.commit()
        
        # Act: Create multiple invoices for the same customer
        invoice_ids = []
        for i in range(num_invoices):
            invoice_id = str(uuid.uuid4())
            invoice = create_valid_invoice(invoice_id, customer_id)
            db_session.add(invoice)
            invoice_ids.append(invoice_id)
        db_session.commit()
        
        # Create multiple payments for each invoice
        payment_count = 0
        for invoice_id in invoice_ids:
            for j in range(num_payments_per_invoice):
                payment_id = str(uuid.uuid4())
                payment = create_valid_payment(payment_id, invoice_id)
                db_session.add(payment)
                payment_count += 1
        db_session.commit()
        
        # Assert: All records were created successfully
        assert db_session.query(Invoice).filter_by(customer_id=customer_id).count() == num_invoices
        assert db_session.query(Payment).count() == payment_count
        
        # Assert: Each invoice has the correct number of payments
        for invoice_id in invoice_ids:
            payments = db_session.query(Payment).filter_by(invoice_id=invoice_id).all()
            assert len(payments) == num_payments_per_invoice


def test_property_25_update_with_invalid_fk_rejected(db_session: Session):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For any update operation that changes a foreign key to an invalid reference,
    the database SHALL reject the operation with an IntegrityError.
    
    This test verifies that foreign key constraints are enforced on updates.
    """
    # Arrange: Create valid customer and invoice
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    
    invoice_id = str(uuid.uuid4())
    invoice = create_valid_invoice(invoice_id, customer_id)
    db_session.add(invoice)
    db_session.commit()
    
    # Act & Assert: Attempt to update invoice with invalid customer_id
    invalid_customer_id = str(uuid.uuid4())
    invoice.customer_id = invalid_customer_id
    
    with pytest.raises(IntegrityError) as exc_info:
        db_session.commit()
    
    # Verify the error is related to foreign key constraint
    error_message = str(exc_info.value).lower()
    assert "foreign key" in error_message or "constraint" in error_message, \
        "Error should indicate foreign key constraint violation"
    
    # Rollback the failed transaction
    db_session.rollback()


def test_property_25_null_fk_when_nullable(db_session: Session):
    """
    Feature: ai-collections-agent, Property 25: Foreign Key Constraint Enforcement
    
    For foreign key columns that are nullable, NULL values SHALL be accepted.
    
    This test verifies that nullable foreign keys work correctly.
    Note: In the current schema, all foreign keys are NOT NULL, so this test
    documents the expected behavior if nullable FKs are added in the future.
    """
    # All current foreign keys are NOT NULL, so this test documents expected behavior
    # If nullable FKs are added, they should accept NULL values
    
    # For now, verify that non-nullable FKs reject NULL
    customer_id = str(uuid.uuid4())
    customer = create_valid_customer(customer_id)
    db_session.add(customer)
    db_session.commit()
    
    # Attempt to create invoice with NULL customer_id should fail
    invoice_id = str(uuid.uuid4())
    invoice = Invoice(
        id=invoice_id,
        customer_id=None,  # NULL foreign key
        invoice_number=f"INV-{invoice_id}",
        amount=Decimal("100.00"),
        due_date=date.today(),
        status="pending",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db_session.add(invoice)
    
    with pytest.raises(IntegrityError):
        db_session.commit()
    
    db_session.rollback()
