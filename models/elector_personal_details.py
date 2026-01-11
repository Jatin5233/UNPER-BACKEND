from sqlalchemy import Column, String, Date, Integer, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from database import Base
import uuid

class ElectorPersonalDetails(Base):
    __tablename__ = "elector_personal_details"

    elector_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("elector.elector_id", ondelete="CASCADE"),
        primary_key=True
    )
    
    first_name = Column(String(100))
    last_name = Column(String(100))
    relation_type = Column(String(50))  # Father/Mother/Husband/Wife/Guardian
    relation_name = Column(String(200))
    gender = Column(String(1))  # M/F/O
    date_of_birth = Column(Date)
    age = Column(Integer)
    mobile_number = Column(String(15))
    email_id = Column(String(255))

    # Relationship to main Elector table
    elector = relationship("Elector", back_populates="personal_details")

    # Constraints
    __table_args__ = (
        CheckConstraint("gender IN ('M', 'F', 'O')", name="chk_gender"),
        CheckConstraint("relation_type IN ('Father', 'Mother', 'Husband', 'Wife', 'Guardian')", name="chk_relation_type"),
    )

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self):
        return f"<ElectorPersonalDetails(elector_id={self.elector_id}, name={self.full_name})>"