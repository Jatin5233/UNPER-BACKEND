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

    # Find user by username
    user = db.query(User).filter(User.name == payload.username).first()
    
    if not user or not verify_password(payload.password, user.password_hash):
        db.close()
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Optional: Check if provided role matches user's actual role
    if payload.role and user.role != payload.role:
        db.close()
        raise HTTPException(status_code=403, detail="Role mismatch")

    # Create token with user information
    token = create_access_token({
        "sub": str(user.id),  # Standard JWT claim for user identifier
        "role": user.role,
        "state": user.state_code,
        "constituency": user.constituency_code,  # Include constituency for DEO/RO/BLO
        "name": user.name
    })

    db.close()

    # Return user data - use actual database values, not payload values
    return {
        "success": True,
        "data": {
            "token": token,
            "user": {
                "name": user.name,
                "role": user.role,
                "state": user.state_code,  # Use DB value
                "district": user.constituency_code,  # Use DB value (constituency_code)
                "constituency": user.constituency_code  # Add this for clarity
            }
        }
    }