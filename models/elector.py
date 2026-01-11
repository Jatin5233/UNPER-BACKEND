from sqlalchemy import Column, String, Date, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from database import Base
import uuid
from datetime import datetime
from sqlalchemy.orm import relationship

class Elector(Base):
    __tablename__ = "elector"

    elector_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    epic_number = Column(String(20), unique=True, nullable=False)
    elector_id_number = Column(String(30))
    unit_id = Column(UUID(as_uuid=True), ForeignKey("administrative_unit.unit_id"))
    registration_date = Column(Date)
    elector_status = Column(String(30))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime)
    personal_details = relationship("ElectorPersonalDetails", back_populates="elector", uselist=False)