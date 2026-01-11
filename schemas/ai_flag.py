from pydantic import BaseModel

class AIFlagCreate(BaseModel):
    elector_id: str
    reason: str
    confidence: float
    severity: str
    model_name: str
    state: str
    district: str
