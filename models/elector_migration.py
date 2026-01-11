from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func
)
from database import Base


class ElectorMigration(Base):
    __tablename__ = "elector_migration"

    migration_id = Column(Integer, primary_key=True, index=True)

    # 🔗 FK
    elector_id = Column(
        Integer,
        ForeignKey("elector.elector_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # 📍 FROM (Old Location)
    from_state = Column(String(100), nullable=False)
    from_district = Column(String(100), nullable=False)
    from_constituency = Column(String(150), nullable=False)
    from_polling_station = Column(String(150))
    from_part_number = Column(String(50))

    # 📍 TO (New Location)
    to_state = Column(String(100), nullable=False)
    to_district = Column(String(100), nullable=False)
    to_constituency = Column(String(150), nullable=False)
    to_polling_station = Column(String(150))
    to_part_number = Column(String(50))

    # 🔁 STATUS
    migration_status = Column(
        String(20),
        nullable=False,
        default="PENDING"
    )

    # ❌ REJECTION / NOTES
    reason = Column(Text)

    # ⏱️ TIMESTAMPS
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )
    completed_at = Column(DateTime)

    __table_args__ = (
        CheckConstraint(
            "migration_status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'REJECTED')",
            name="chk_migration_status"
        ),
    )

    def __repr__(self):
        return (
            f"<ElectorMigration("
            f"id={self.migration_id}, "
            f"elector_id={self.elector_id}, "
            f"status={self.migration_status})>"
        )
