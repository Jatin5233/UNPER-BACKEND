from database import SessionLocal
from models.user import User
from auth.security import hash_password

def seed_user():
    db = SessionLocal()

    existing = db.query(User).filter(User.name == "cec_admin").first()
    if existing:
        print("CEC user already exists")
        db.close()
        return

    cec = User(
        name="cec_admin",
        password_hash=hash_password("cec123"),
        role="CEC",
        state_code="NATIONAL",
        
    )

    db.add(cec)
    db.commit()
    db.close()

    print("✅ CEC user created")

if __name__ == "__main__":
    seed_user()
