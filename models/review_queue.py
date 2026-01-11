from sqlalchemy import Column, Integer, String, TIMESTAMP, Boolean, Text, ForeignKey
from sqlalchemy.sql import func
from models import Base
from sqlalchemy.dialects.postgresql import UUID

class ReviewQueue(Base):
    __tablename__ = "review_queue"

    id = Column(Integer, primary_key=True, index=True)
    elector_id = Column(UUID(as_uuid=True), ForeignKey("elector.elector_id"), nullable=False, index=True)
    queue_type = Column(String, default="MIGRATION")  # MIGRATION, NEW_REGISTRATION, CORRECTION
    
    # Status fields
    review_status = Column(String, default="PENDING")  # PENDING, APPROVED, REJECTED
    status = Column(String, default="PENDING")  # For backward compatibility
    
    # Assignment fields
    assigned_to = Column(Integer, ForeignKey("users.id"))
    assigned_date = Column(TIMESTAMP, default=func.now())
    
    # Review fields
    reviewed_date = Column(TIMESTAMP, nullable=True)
    comments = Column(Text, nullable=True)
    
    # Priority and form type
    priority_flag = Column(Boolean, default=False)
    form_type = Column(String, nullable=True)  # Form-6, Form-7, Form-8, etc.
    
    # Timestamps
    created_at = Column(TIMESTAMP, default=func.now())
    updated_at = Column(TIMESTAMP, default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<ReviewQueue(id={self.id}, elector_id={self.elector_id}, status={self.review_status})>"