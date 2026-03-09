"""Customer database model."""
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Enum
from sqlalchemy.orm import relationship
from app.models.base import Base


class Customer(Base):
    """Customer model representing account holders."""
    
    __tablename__ = "customers"
    
    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    phone = Column(String)
    address = Column(Text)
    account_status = Column(
        Enum("active", "suspended", "closed", name="account_status_enum"),
        default="active",
        nullable=False
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    invoices = relationship("Invoice", back_populates="customer", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="customer", cascade="all, delete-orphan")
