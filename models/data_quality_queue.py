from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from database import Base
import uuid
from datetime import datetime

class DataQualityQueue(Base):
    __tablename__ = "data_quality_queue"

    suspicious_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    elector_id = Column(UUID(as_uuid=True), ForeignKey("elector.elector_id"))
    suspicion_type = Column(String(50))
    suspicion_reason = Column(Text)
    detected_by = Column(String(50))
    detected_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(30))
