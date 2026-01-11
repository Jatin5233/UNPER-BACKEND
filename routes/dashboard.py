from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from auth.dependencies import get_current_user
from models.user import User
from models import (
    Elector,
    ElectorMigration,
    PollingStation,
    DataQualityQueue,
    ElectorAddress
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/national")
def national_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 🔒 ROLE CHECK
    if current_user.role != "CEC":
        raise HTTPException(status_code=403, detail="Access denied")

    # 📊 METRIC CARDS
    total_electors = db.query(func.count(Elector.elector_id)).scalar()

    pending_migrations = (
        db.query(func.count(ElectorMigration.migration_id))
        .filter(ElectorMigration.migration_status == "PENDING")
        .scalar()
    )

    duplicate_alerts = (
        db.query(func.count(DataQualityQueue.suspicious_id))
        .filter(DataQualityQueue.status == "OPEN")
        .scalar()
    )

    polling_stations = db.query(func.count(PollingStation.polling_station_id)).scalar()

    # 📊 STATE-WISE ELECTOR DISTRIBUTION (FIXED - WITH PROPER JOIN)
    # Option 1: If ElectorAddress has one-to-one relationship with Elector
    state_distribution = (
        db.query(
            ElectorAddress.state_name,
            func.count(Elector.elector_id)
        )
        .join(Elector, Elector.elector_id == ElectorAddress.elector_id)
        .group_by(ElectorAddress.state_name)
        .order_by(func.count(Elector.elector_id).desc())
        .limit(20)  # Limit to top 20 states for better visualization
        .all()
    )

    # 🐛 DEBUG: Print to see what's happening
    print(f"Total electors found: {total_electors}")
    print(f"State distribution results: {state_distribution}")
    
    # Check if there are electors without addresses
    electors_without_address = (
        db.query(func.count(Elector.elector_id))
        .outerjoin(ElectorAddress, Elector.elector_id == ElectorAddress.elector_id)
        .filter(ElectorAddress.elector_id.is_(None))
        .scalar()
    )
    print(f"Electors without address: {electors_without_address}")

    return {
        "cards": {
            "totalElectors": total_electors or 0,
            "pendingMigrations": pending_migrations or 0,
            "duplicateAlerts": duplicate_alerts or 0,
            "pollingStations": polling_stations or 0
        },
        "stateDistribution": [
            {"state": state, "count": count}
            for state, count in state_distribution
        ]
    }