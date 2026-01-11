from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
from models.user import User
from auth.security import verify_password
from auth.jwt import create_access_token
from schemas.auth import LoginRequest

router = APIRouter()

@router.post("/login")
def login(payload: LoginRequest):
    db: Session = SessionLocal()

    user = db.query(User).filter(User.name == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        db.close()
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if payload.role and user.role != payload.role:
        db.close()
        raise HTTPException(status_code=403, detail="Role mismatch")

    token = create_access_token({
        "user_id": user.id,
        "role": user.role,
        "state": user.state_code,
        "district": payload.district
    })

    db.close()

    return {
        "success": True,
        "data": {
            "token": token,
            "user": {
                "name": user.name,
                "role": user.role,
                "state": payload.state or user.state_code,
                "district": payload.district
            }
        }
    }
