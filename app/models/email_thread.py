"""EmailThread database model."""
from datetime import datetime
from sqlalchemy import Column, String, Numeric, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base


class EmailThread(Base):
    """EmailThread model representing email conversations."""
    
    __tablename__ = "email_threads"
    
    id = Column(String, primary_key=True)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False, index=True)
    sender = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    intent = Column(String, nullable=True)
    intent_confidence = Column(Numeric(3, 2), nullable=True)
    response_body = Column(Text, nullable=True)
    response_sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    case = relationship("Case", back_populates="email_threads")
