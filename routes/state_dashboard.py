from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case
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
from typing import Optional

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/state")
def state_dashboard(
    state_name: str = Query(..., description="Name of the state"),
    district_name: Optional[str] = Query(None, description="Optional district filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get state-level dashboard data with optional district filtering
    Accessible by: DEO, BLO, CEO, CEC
    """
    # 🔒 ROLE CHECK - Allow state/district level officers
    allowed_roles = ["DEO", "BLO", "CEO", "CEC"]
    if current_user.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="Access denied")

    # Base query for the selected state
    base_query = db.query(ElectorAddress).filter(
        ElectorAddress.state_name == state_name
    )
    
    # Apply district filter if provided
    if district_name and district_name != "All":
        base_query = base_query.filter(ElectorAddress.district_name == district_name)

    # 📊 STATE/DISTRICT SUMMARY CARDS
    
    # Total electors in state/district
    total_electors = (
        base_query.join(Elector, Elector.elector_id == ElectorAddress.elector_id)
        .with_entities(func.count(Elector.elector_id))
        .scalar() or 0
    )

    # Pending migrations in state/district
    pending_migrations = (
        db.query(func.count(ElectorMigration.migration_id))
        .join(Elector, Elector.elector_id == ElectorMigration.elector_id)
        .join(ElectorAddress, ElectorAddress.elector_id == Elector.elector_id)
        .filter(
            ElectorMigration.migration_status == "PENDING",
            ElectorAddress.state_name == state_name
        )
    )
    if district_name and district_name != "All":
        pending_migrations = pending_migrations.filter(
            ElectorAddress.district_name == district_name
        )
    pending_migrations = pending_migrations.scalar() or 0

    # Polling stations in state/district
    polling_stations_query = db.query(func.count(PollingStation.polling_station_id))
    # Note: Adjust this if your PollingStation model has state/district fields
    # For now, counting all stations - you may need to add state/district to PollingStation model
    polling_stations = polling_stations_query.scalar() or 0

    # Verification queue (duplicate alerts) in state/district
    verification_queue = (
        db.query(func.count(DataQualityQueue.suspicious_id))
        .filter(DataQualityQueue.status == "OPEN")
        .scalar() or 0
    )

    # 📊 DISTRICT-WISE BREAKDOWN (only if viewing entire state)
    district_data = []
    if not district_name or district_name == "All":
        district_stats = (
            db.query(
                ElectorAddress.district_name,
                func.count(Elector.elector_id).label("total_electors"),
                func.count(
                    case(
                        (ElectorMigration.migration_status == "PENDING", 1)
                    )
                ).label("pending_migrations")
            )
            .join(Elector, Elector.elector_id == ElectorAddress.elector_id)
            .outerjoin(
                ElectorMigration, 
                ElectorMigration.elector_id == Elector.elector_id
            )
            .filter(ElectorAddress.state_name == state_name)
            .group_by(ElectorAddress.district_name)
            .order_by(func.count(Elector.elector_id).desc())
            .all()
        )

        district_data = [
            {
                "district": district,
                "electors": count,
                "pending": pending,
                "stations": 0  # Add this if you have district info in PollingStation
            }
            for district, count, pending in district_stats
        ]

    # 📊 CONSTITUENCY-WISE BREAKDOWN
    # Get assembly constituencies in the selected state/district
    constituency_stats = (
        db.query(
            ElectorAddress.assembly_constituency,
            ElectorAddress.district_name,
            func.count(Elector.elector_id).label("total_electors"),
            func.count(
                case(
                    (ElectorMigration.migration_status == "PENDING", 1)
                )
            ).label("pending"),
            func.count(
                case(
                    (ElectorMigration.migration_status == "APPROVED", 1)
                )
            ).label("verified"),
            func.min(ElectorAddress.part_number).label("part_start"),
            func.max(ElectorAddress.part_number).label("part_end")
        )
        .join(Elector, Elector.elector_id == ElectorAddress.elector_id)
        .outerjoin(
            ElectorMigration,
            ElectorMigration.elector_id == Elector.elector_id
        )
        .filter(ElectorAddress.state_name == state_name)
    )
    
    if district_name and district_name != "All":
        constituency_stats = constituency_stats.filter(
            ElectorAddress.district_name == district_name
        )
    
    constituency_stats = (
        constituency_stats
        .group_by(
            ElectorAddress.assembly_constituency,
            ElectorAddress.district_name
        )
        .order_by(func.count(Elector.elector_id).desc())
        .limit(20)  # Top 20 constituencies
        .all()
    )

    constituencies = [
        {
            "name": constituency or "Unknown",
            "district": district,
            "electors": total,
            "pending": pending or 0,
            "verified": verified or 0,
            "station": f"{part_start or 'N/A'} to {part_end or 'N/A'}"
        }
        for constituency, district, total, pending, verified, part_start, part_end 
        in constituency_stats
    ]

    # 📊 GET ALL AVAILABLE STATES AND DISTRICTS
    all_states = (
        db.query(ElectorAddress.state_name)
        .distinct()
        .order_by(ElectorAddress.state_name)
        .all()
    )
    states_list = [s[0] for s in all_states]

    districts_in_state = (
        db.query(ElectorAddress.district_name)
        .filter(ElectorAddress.state_name == state_name)
        .distinct()
        .order_by(ElectorAddress.district_name)
        .all()
    )
    districts_list = ["All"] + [d[0] for d in districts_in_state if d[0]]

    return {
        "selectedState": state_name,
        "selectedDistrict": district_name or "All",
        "states": states_list,
        "districts": districts_list,
        "cards": {
            "totalElectors": total_electors,
            "pendingMigrations": pending_migrations,
            "pollingStations": polling_stations,
            "verificationQueue": verification_queue
        },
        "districtData": district_data,
        "constituencies": constituencies
    }