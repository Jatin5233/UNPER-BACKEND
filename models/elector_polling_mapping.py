from sqlalchemy import Column, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from database import Base
import uuid
from datetime import date

class ElectorPollingMapping(Base):
    __tablename__ = "elector_polling_mapping"

    elector_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("elector.elector_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )
    
    polling_station_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("polling_station.polling_station_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )
    
    assigned_date = Column(Date, nullable=False, default=date.today)