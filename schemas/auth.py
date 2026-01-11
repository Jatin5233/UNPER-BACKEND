from pydantic import BaseModel
from typing import Optional

class LoginRequest(BaseModel):
    username: str
    password: str
    role: str
    state: Optional[str] = None
    district: Optional[str] = None
