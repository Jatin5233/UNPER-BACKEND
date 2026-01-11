from sqlalchemy import Column, String, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base


class ElectorAddress(Base):
    __tablename__ = "elector_address"

    address_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    elector_id = Column(
        UUID(as_uuid=True),
        ForeignKey("elector.elector_id", ondelete="CASCADE"),
        nullable=False
    )

    address_type = Column(String)  # PERMANENT / TEMPORARY
    house_name = Column(String)
    house_number = Column(String)

    address_line_1 = Column(String)
    address_line_2 = Column(String)
    address_line_3 = Column(String)
    address_line_4 = Column(String)
    address_line_5 = Column(String)

    state_name = Column(String, nullable=False)
    district_name = Column(String)
    assembly_constituency = Column(String)
    part_number = Column(String)

    valid_from = Column(Date)
    valid_to = Column(Date)
