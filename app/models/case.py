"""Case database model."""
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.models.base import Base


class Case(Base):
    """Case model representing collection workflow instances."""
    
    __tablename__ = "cases"
    
    id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False, index=True)
    invoice_id = Column(String, ForeignKey("invoices.id"), nullable=False, index=True)
    status = Column(
        Enum("open", "in_progress", "escalated", "resolved", "closed", name="case_status_enum"),
        default="open",
        nullable=False
    )
    escalation_flag = Column(Boolean, default=False, nullable=False, index=True)
    escalation_reason = Column(Text, nullable=True)
    escalated_at = Column(DateTime, nullable=True)
    assigned_collector = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    customer = relationship("Customer", back_populates="cases")
    invoice = relationship("Invoice", back_populates="cases")
    email_threads = relationship("EmailThread", back_populates="case", cascade="all, delete-orphan")
