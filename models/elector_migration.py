from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, 
    CheckConstraint, func, Boolean
)
from sqlalchemy.dialects.postgresql import UUID
from database import Base


class ElectorMigration(Base):
    __tablename__ = "elector_migration"

    migration_id = Column(Integer, primary_key=True, index=True)
    elector_id = Column(
        UUID(as_uuid=True),
        ForeignKey("elector.elector_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Location fields
    from_state = Column(String(100), nullable=False)
    from_district = Column(String(100), nullable=False)
    from_constituency = Column(String(150), nullable=False)
    from_polling_station = Column(String(150))
    from_part_number = Column(String(50))

    to_state = Column(String(100), nullable=False)
    to_district = Column(String(100), nullable=False)
    to_constituency = Column(String(150), nullable=False)
    to_polling_station = Column(String(150))
    to_part_number = Column(String(50))

    # Status and approval tracking
    migration_status = Column(
        String(20),
        nullable=False,
        default="PENDING"
    )
    
    # Two-stage approval system - FIXED: Remove ForeignKey constraint from model
    source_ro_approved = Column(Boolean, default=False)
    source_ro_approved_by = Column(Integer)  # Removed ForeignKey
    source_ro_approved_at = Column(DateTime)
    source_ro_notes = Column(Text)
    
    destination_ro_approved = Column(Boolean, default=False)
    destination_ro_approved_by = Column(Integer)  # Removed ForeignKey
    destination_ro_approved_at = Column(DateTime)
    destination_ro_notes = Column(Text)

    reason = Column(Text)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    completed_at = Column(DateTime)

    __table_args__ = (
        CheckConstraint(
            "migration_status IN ('PENDING', 'AWAITING_DESTINATION_APPROVAL', 'COMPLETED', 'REJECTED')",
            name="chk_migration_status"
        ),
    )