from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
from models.review_queue import ReviewQueue
from models.ai_flag import AIFlag
from models.audit_log import AuditLog
from auth.dependencies import get_current_user

router = APIRouter()

@router.get("/queue")
def get_review_queue(current_user=Depends(get_current_user)):
    if current_user.role not in ["CEO", "DEO"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    db: Session = SessionLocal()

    queue = (
        db.query(ReviewQueue, AIFlag)
        .join(AIFlag, AIFlag.elector_id == ReviewQueue.elector_id)
        .filter(ReviewQueue.status == "PENDING")
        .all()
    )

    db.close()

    return [
        {
            "queue_id": q.id,
            "elector_id": f.elector_id,
            "reason": f.reason,
            "confidence": float(f.confidence),
            "severity": f.severity,
            "model": f.model_name,
            "status": q.status
        }
        for q, f in queue
    ]

@router.post("/{queue_id}/approve")
def approve_flag(queue_id: int, current_user=Depends(get_current_user)):
    if current_user.role not in ["CEO", "DEO"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    db: Session = SessionLocal()

    queue_item = db.query(ReviewQueue).filter(ReviewQueue.id == queue_id).first()
    if not queue_item:
        db.close()
        raise HTTPException(status_code=404, detail="Queue item not found")

    queue_item.status = "APPROVED"
    queue_item.assigned_to = current_user.id

    # 🔐 Audit log
    audit = AuditLog(
        actor_id=current_user.id,
        action="FLAG_APPROVED",
        entity_type="ELECTOR",
        entity_id=queue_item.elector_id
    )

    db.add(audit)
    db.commit()
    db.close()

    return {
        "success": True,
        "message": "Flag approved"
    }

@router.post("/{queue_id}/reject")
def reject_flag(queue_id: int, current_user=Depends(get_current_user)):
    if current_user.role not in ["CEO", "DEO"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    db: Session = SessionLocal()

    queue_item = db.query(ReviewQueue).filter(ReviewQueue.id == queue_id).first()
    if not queue_item:
        db.close()
        raise HTTPException(status_code=404, detail="Queue item not found")

    queue_item.status = "REJECTED"
    queue_item.assigned_to = current_user.id

    audit = AuditLog(
        actor_id=current_user.id,
        action="FLAG_REJECTED",
        entity_type="ELECTOR",
        entity_id=queue_item.elector_id
    )

    db.add(audit)
    db.commit()
    db.close()

    return {
        "success": True,
        "message": "Flag rejected"
    }
