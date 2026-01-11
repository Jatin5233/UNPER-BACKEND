from database import SessionLocal
from models.user import User
from auth.security import hash_password

def seed_users():
    db = SessionLocal()

    users_to_create = [
        {
            "name": "cec_admin",
            "password": "cec123",
            "role": "CEC",
            "state_code": "NATIONAL",
            "constituency_code": None,
            "description": "Chief Election Commissioner - National Level"
        },
        {
            "name": "ceo_maharashtra",
            "password": "ceo123",
            "role": "CEO",
            "state_code": "Maharashtra",
            "constituency_code": None,
            "description": "Chief Electoral Officer - Maharashtra"
        },
        {
            "name": "ceo_karnataka",
            "password": "ceo123",
            "role": "CEO",
            "state_code": "Karnataka",
            "constituency_code": None,
            "description": "Chief Electoral Officer - Karnataka"
        },
        {
            "name": "deo_mumbai",
            "password": "deo123",
            "role": "DEO",
            "state_code": "Maharashtra",
            "constituency_code": "Mumbai",
            "description": "District Election Officer - Mumbai"
        },
        {
            "name": "deo_pune",
            "password": "deo123",
            "role": "DEO",
            "state_code": "Maharashtra",
            "constituency_code": "Pune",
            "description": "District Election Officer - Pune"
        },
        {
            "name": "deo_bangalore",
            "password": "deo123",
            "role": "DEO",
            "state_code": "Karnataka",
            "constituency_code": "Bangalore",
            "description": "District Election Officer - Bangalore"
        },
        {
            "name": "ro_andheri",
            "password": "ro123",
            "role": "RO",
            "state_code": "Maharashtra",
            "constituency_code": "Andheri West",
            "description": "Returning Officer - Andheri West"
        },
        {
            "name": "ro_koregaon",
            "password": "ro123",
            "role": "RO",
            "state_code": "Maharashtra",
            "constituency_code": "Koregaon Park",
            "description": "Returning Officer - Koregaon Park"
        },
        {
            "name": "ro_indiranagar",
            "password": "ro123",
            "role": "RO",
            "state_code": "Karnataka",
            "constituency_code": "Indiranagar",
            "description": "Returning Officer - Indiranagar"
        },
        {
            "name": "blo_andheri_001",
            "password": "blo123",
            "role": "BLO",
            "state_code": "Maharashtra",
            "constituency_code": "Andheri West",
            "description": "Booth Level Officer - Andheri West Booth 001"
        },
        {
            "name": "blo_andheri_002",
            "password": "blo123",
            "role": "BLO",
            "state_code": "Maharashtra",
            "constituency_code": "Andheri West",
            "description": "Booth Level Officer - Andheri West Booth 002"
        },
        {
            "name": "blo_koregaon_001",
            "password": "blo123",
            "role": "BLO",
            "state_code": "Maharashtra",
            "constituency_code": "Koregaon Park",
            "description": "Booth Level Officer - Koregaon Park Booth 001"
        },
        {
            "name": "blo_indiranagar_001",
            "password": "blo123",
            "role": "BLO",
            "state_code": "Karnataka",
            "constituency_code": "Indiranagar",
            "description": "Booth Level Officer - Indiranagar Booth 001"
        },
        {
            "name": "citizen_user",
            "password": "citizen123",
            "role": "Citizen",
            "state_code": "Maharashtra",
            "constituency_code": None,
            "description": "Regular Citizen/Elector"
        }
    ]

    created_count = 0
    skipped_count = 0

    for user_data in users_to_create:
        existing = db.query(User).filter(User.name == user_data["name"]).first()
        if existing:
            print(f"⏭️  User '{user_data['name']}' already exists - skipped")
            skipped_count += 1
            continue

        new_user = User(
            name=user_data["name"],
            password_hash=hash_password(user_data["password"]),
            role=user_data["role"],
            state_code=user_data["state_code"],
            constituency_code=user_data["constituency_code"]
        )

        db.add(new_user)
        created_count += 1
        print(f"✅ Created: {user_data['name']} ({user_data['description']})")

    db.commit()
    db.close()

    print(f"\n📊 Summary:")
    print(f"   Created: {created_count} users")
    print(f"   Skipped: {skipped_count} users (already existed)")
    print(f"   Total: {len(users_to_create)} users")
    
    print(f"\n🔐 Login Credentials:")
    print("=" * 60)
    for user_data in users_to_create:
        print(f"Username: {user_data['name']:<20} Password: {user_data['password']:<12} Role: {user_data['role']}")
    print("=" * 60)

if __name__ == "__main__":
    seed_users()