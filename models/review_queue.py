from sqlalchemy import Column, Integer, String, TIMESTAMP
from models import Base

class ReviewQueue(Base):
    __tablename__ = "review_queue"

    id = Column(Integer, primary_key=True, index=True)
    elector_id = Column(String)
    queue_type = Column(String)
    status = Column(String, default="PENDING")
    assigned_to = Column(Integer)
    created_at = Column(TIMESTAMP)
