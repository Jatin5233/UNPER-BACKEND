from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from auth.dependencies import get_current_user
from models import Elector, ElectorMigration
from models.user import User
from datetime import date

router = APIRouter(prefix="/migrations", tags=["Migration Workflow"])

def calculate_age(dob):
    return date.today().year - dob.year if dob else None

def map_status(status):
    return {
        "PENDING": "pending",
        "IN_PROGRESS": "partial",
        "COMPLETED": "completed",
        "REJECTED": "rejected"
    }.get(status, "pending")

def stage_label(status):
    return {
        "PENDING": "Submitted by Elector",
        "IN_PROGRESS": "Under Verification",
        "COMPLETED": "Migration Completed",
        "REJECTED": "Rejected by Authority"
    }.get(status, "")

@router.get("/workflow")
def migration_workflow(
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = (
        db.query(ElectorMigration, Elector)
        .join(Elector, Elector.elector_id == ElectorMigration.elector_id)
    )

    if status:
        status_map = {
            "pending": "PENDING",
            "partial": "IN_PROGRESS",
            "completed": "COMPLETED",
            "rejected": "REJECTED"
        }
        query = query.filter(
            ElectorMigration.migration_status == status_map.get(status.upper())
        )

    rows = query.order_by(ElectorMigration.created_at.desc()).all()

    migrations = []
    for m, e in rows:
        migrations.append({
            "id": str(m.migration_id),
            "applicantName": f"{e.first_name} {e.last_name}",
            "firstName": e.first_name,
            "lastName": e.last_name,
            "gender": e.gender,
            "age": calculate_age(e.date_of_birth),
            "dateOfBirth": str(e.date_of_birth),
            "mobile": e.mobile,
            "email": e.email,

            "epicNumber": e.epic_number,
            "electorIdNumber": str(e.elector_id),
            "electorStatus": e.status,

            "oldConstituency": m.from_constituency,
            "oldState": m.from_state,
            "oldDistrict": m.from_district,
            "oldPartNumber": m.from_part_number,
            "oldPollingStation": m.from_polling_station,

            "newConstituency": m.to_constituency,
            "newState": m.to_state,
            "newDistrict": m.to_district,
            "newPartNumber": m.to_part_number,
            "newPollingStation": m.to_polling_station,

            "appliedDate": m.created_at.strftime("%d %b %Y"),
            "completedDate": (
                m.completed_at.strftime("%d %b %Y")
                if m.completed_at else None
            ),

            "status": map_status(m.migration_status),
            "migrationStatus": m.migration_status,
            "currentStage": stage_label(m.migration_status),
            "isInterstate": m.from_state != m.to_state
        })

    status_counts = {
        "all": db.query(ElectorMigration).count(),
        "pending": db.query(ElectorMigration)
            .filter(ElectorMigration.migration_status == "PENDING").count(),
        "partial": db.query(ElectorMigration)
            .filter(ElectorMigration.migration_status == "IN_PROGRESS").count(),
        "completed": db.query(ElectorMigration)
            .filter(ElectorMigration.migration_status == "COMPLETED").count(),
        "rejected": db.query(ElectorMigration)
            .filter(ElectorMigration.migration_status == "REJECTED").count()
    }

    return {
        "migrations": migrations,
        "statusCounts": status_counts
    }

@router.post("/workflow/{migration_id}/approve")
def approve_migration(
    migration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    migration = db.query(ElectorMigration).get(migration_id)
    if not migration:
        raise HTTPException(404, "Migration not found")

    if migration.migration_status == "PENDING":
        migration.migration_status = "IN_PROGRESS"
    elif migration.migration_status == "IN_PROGRESS":
        migration.migration_status = "COMPLETED"
        migration.completed_at = func.now()

    db.commit()
    return {"message": "Migration updated successfully"}

@router.post("/workflow/{migration_id}/reject")
def reject_migration(
    migration_id: int,
    reason: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    migration = db.query(ElectorMigration).get(migration_id)
    if not migration:
        raise HTTPException(404, "Migration not found")

    migration.migration_status = "REJECTED"
    migration.reason = reason
    db.commit()

    return {"message": "Migration rejected"}
