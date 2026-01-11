from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from models import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(Text, nullable=False)
    role = Column(String, nullable=False)
    state_code = Column(String, nullable=False)
    constituency_code = Column(String)
    password_hash = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP)
