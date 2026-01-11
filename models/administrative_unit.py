from sqlalchemy import Column, String, Integer
from sqlalchemy.dialects.postgresql import UUID
from database import Base
import uuid

class AdministrativeUnit(Base):
    __tablename__ = "administrative_unit"

    unit_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    state_name = Column(String(100), nullable=False)
    district_name = Column(String(100))
    assembly_constituency = Column(String(150))
    part_number = Column(Integer)
