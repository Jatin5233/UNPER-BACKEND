from fastapi import APIRouter
from sqlalchemy.orm import Session
from database import SessionLocal
from models.ai_flag import AIFlag
from models.review_queue import ReviewQueue
from schemas.ai_flag import AIFlagCreate

router = APIRouter()

@router.post("/flag")
def ingest_ai_flag(payload: AIFlagCreate):
    db: Session = SessionLocal()

    # 1️⃣ Store AI flag
    flag = AIFlag(
        elector_id=payload.elector_id,
        reason=payload.reason,
        confidence=payload.confidence,
        severity=payload.severity,
        model_name=payload.model_name
    )

    db.add(flag)
    db.commit()
    db.refresh(flag)

    # 🔥 STORE ID NOW (BEFORE ANY OTHER COMMIT)
    flag_id = flag.id

    # 2️⃣ Add to review queue
    queue_item = ReviewQueue(
        elector_id=payload.elector_id,
        queue_type="AI_FLAG",
        status="PENDING"
    )

    db.add(queue_item)
    db.commit()

    db.close()

    return {
        "success": True,
        "message": "AI flag ingested and queued for review",
        "flag_id": flag_id
    }
