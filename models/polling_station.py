from sqlalchemy import Column, String, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from database import Base
import uuid

class PollingStation(Base):
    __tablename__ = "polling_station"

    polling_station_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    unit_id = Column(UUID(as_uuid=True), ForeignKey("administrative_unit.unit_id"))
    polling_station_name = Column(String(100))
    section_details = Column(String(255))
    latitude = Column(Numeric)
    longitude = Column(Numeric)
