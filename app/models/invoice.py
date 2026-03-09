"""Invoice database model."""
from datetime import datetime
from sqlalchemy import Column, String, Numeric, Date, DateTime, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.models.base import Base


class Invoice(Base):
    """Invoice model representing customer invoices."""
    
    __tablename__ = "invoices"
    
    id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False, index=True)
    invoice_number = Column(String, unique=True, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(
        Enum("pending", "paid", "overdue", "disputed", name="invoice_status_enum"),
        default="pending",
        nullable=False
    )
    promise_to_pay_date = Column(Date, nullable=True)
    promise_updated_at = Column(DateTime, nullable=True)
    promise_source = Column(String, nullable=True)  # "AI agent" or "human collector"
    pdf_path = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    customer = relationship("Customer", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="invoice", cascade="all, delete-orphan")
