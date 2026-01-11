from sqlalchemy import Column, Integer, String, Text, Numeric, TIMESTAMP
from models import Base

class AIFlag(Base):
    __tablename__ = "ai_flags"

    id = Column(Integer, primary_key=True, index=True)
    elector_id = Column(String)
    model_name = Column(String)
    reason = Column(Text)
    confidence = Column(Numeric(3, 2))
    severity = Column(String)
    created_at = Column(TIMESTAMP)
