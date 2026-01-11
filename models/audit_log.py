from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from models import Base

class AuditLog(Base):
    __tablename__ = "auditaudit_log"

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer)
    action = Column(Text)
    entity_type = Column(String)
    entity_id = Column(String)
    blockchain_tx = Column(Text)
    created_at = Column(TIMESTAMP)
