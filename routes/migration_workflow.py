from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_
from database import get_db
from auth.dependencies import get_current_user
from models.elector_migration import ElectorMigration
from models.elector import Elector
from models.elector_personal_details import ElectorPersonalDetails
from models.user import User
from datetime import date, datetime
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/migrations", tags=["Migration Workflow"])

class ApprovalRequest(BaseModel):
    notes: str = ""

def calculate_age(dob):
    return date.today().year - dob.year if dob else None

def map_status(status, source_approved, dest_approved):
    """Map database status to display status"""
    if status == "REJECTED":
        return "rejected"
    elif status == "COMPLETED":
        return "completed"
    elif status == "AWAITING_DESTINATION_APPROVAL":
        return "partial"
    elif status == "PENDING":
        return "pending"
    return "pending"

def stage_label(status, source_approved, dest_approved):
    """Get human-readable stage label"""
    if status == "REJECTED":
        return "Rejected by Authority"
    elif status == "COMPLETED":
        return "Migration Completed"
    elif status == "AWAITING_DESTINATION_APPROVAL":
        return "Awaiting Destination RO Approval"
    elif status == "PENDING" and not source_approved:
        return "Awaiting Source RO Approval"
    return "Pending Review"

@router.get("/workflow/debug")
def debug_workflow(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Debug endpoint - call this first to diagnose issues"""
    
    # Check total migrations
    total_migrations = db.query(ElectorMigration).count()
    
    # Get sample migrations
    sample_migrations = db.query(ElectorMigration).limit(5).all()
    
    # Get unique constituencies
    constituencies = db.query(ElectorMigration.from_constituency).distinct().all()
    constituency_list = [c[0] for c in constituencies]
    
    # Check if user's constituency matches
    matches = []
    if current_user.constituency_code:
        matches = db.query(ElectorMigration).filter(
            or_(
                ElectorMigration.from_constituency == current_user.constituency_code,
                ElectorMigration.to_constituency == current_user.constituency_code
            )
        ).all()
    
    return {
        "user_info": {
            "id": current_user.id,
            "name": current_user.name,
            "role": current_user.role,
            "constituency_code": current_user.constituency_code,
            "state_code": current_user.state_code
        },
        "database_info": {
            "total_migrations": total_migrations,
            "constituencies_in_migrations": constituency_list,
            "sample_migrations": [
                {
                    "id": m.migration_id,
                    "from": m.from_constituency,
                    "to": m.to_constituency,
                    "status": m.migration_status
                } for m in sample_migrations
            ]
        },
        "match_info": {
            "user_constituency": current_user.constituency_code,
            "matching_migrations": len(matches),
            "exact_match_found": current_user.constituency_code in constituency_list,
            "diagnosis": (
                f"✅ Your constituency '{current_user.constituency_code}' matches! Found {len(matches)} migrations."
                if len(matches) > 0
                else f"❌ No match! Your constituency '{current_user.constituency_code}' is not in {constituency_list}. Please update your user record."
            )
        },
        "sql_fix": f"UPDATE users SET constituency_code = '{constituency_list[0]}' WHERE id = {current_user.id};" if constituency_list else "No constituencies found in migrations"
    }

@router.get("/workflow")
def migration_workflow(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get migration workflow with role-based filtering"""
    
    print(f"\n{'='*60}")
    print(f"🔍 MIGRATION WORKFLOW API CALLED - DEBUG VERSION")
    print(f"{'='*60}")
    print(f"👤 User: {current_user.name} (ID: {current_user.id})")
    print(f"🎭 Role: {current_user.role}")
    print(f"🏛️ Constituency: '{current_user.constituency_code}'")
    print(f"🗺️ State: '{current_user.state_code}'")
    print(f"📊 Status filter: {status or 'None'}")
    print(f"{'='*60}\n")
    
    # First, check if Elector table has data
    elector_count = db.query(Elector).count()
    print(f"📋 Elector table count: {elector_count}")
    
    # Check if we have any migrations at all
    all_migrations_count = db.query(ElectorMigration).count()
    print(f"📋 Total migrations in DB: {all_migrations_count}")
    
    if all_migrations_count == 0:
        print("❌ NO MIGRATIONS IN DATABASE!")
        return {"migrations": [], "statusCounts": {"all": 0, "pending": 0, "partial": 0, "completed": 0, "rejected": 0}}
    
    # Show first few migrations
    sample_migrations = db.query(ElectorMigration).limit(3).all()
    for i, m in enumerate(sample_migrations):
        print(f"📝 Migration {i+1}: ID={m.migration_id}, Status={m.migration_status}, From={m.from_constituency}, To={m.to_constituency}")
    
    # Base query
    query = (
        db.query(ElectorMigration, Elector, ElectorPersonalDetails)
        .join(Elector, Elector.elector_id == ElectorMigration.elector_id)
        .outerjoin(ElectorPersonalDetails, ElectorPersonalDetails.elector_id == Elector.elector_id)
    )
    
    print(f"\n🔍 Query before filtering: {query}")
    
    # Apply role-based filtering
    if current_user.role == "RO":
        if not current_user.constituency_code:
            print("⚠️ WARNING: RO user has no constituency_code!")
            return {"migrations": [], "statusCounts": {"all": 0, "pending": 0, "partial": 0, "completed": 0, "rejected": 0}}
        
        print(f"🔍 Filtering for RO: {current_user.constituency_code}")
        query = query.filter(
            or_(
                ElectorMigration.from_constituency == current_user.constituency_code,
                ElectorMigration.to_constituency == current_user.constituency_code
            )
        )
    
    elif current_user.role == "CEO":
        print(f"🔍 Filtering for CEO: State = {current_user.state_code}")
        if current_user.state_code:
            query = query.filter(
                or_(
                    ElectorMigration.from_state == current_user.state_code,
                    ElectorMigration.to_state == current_user.state_code
                )
            )
    
    elif current_user.role == "DEO":
        district = current_user.constituency_code  # For DEO, constituency_code might store district
        print(f"🔍 Filtering for DEO: State = {current_user.state_code}, District = {district}")
        if current_user.state_code and district:
            query = query.filter(
                or_(
                    and_(
                        ElectorMigration.from_state == current_user.state_code,
                        ElectorMigration.from_district == district
                    ),
                    and_(
                        ElectorMigration.to_state == current_user.state_code,
                        ElectorMigration.to_district == district
                    )
                )
            )
    
    # CEC and EC should see ALL migrations - NO FILTERING
    elif current_user.role in ["CEC", "EC"]:
        print(f"🔍 {current_user.role} - No filtering (can see all)")
        # No filtering applied - that's correct!
    
    else:
        print(f"🔍 Role '{current_user.role}' - No special filtering")

    # Apply status filter
    if status:
        status_map = {
            "pending": "PENDING",
            "in_progress": "AWAITING_DESTINATION_APPROVAL",
            "partial": "AWAITING_DESTINATION_APPROVAL",
            "completed": "COMPLETED",
            "rejected": "REJECTED"
        }
        db_status = status_map.get(status.lower())
        if db_status:
            print(f"🔍 Status filter applied: {db_status}")
            query = query.filter(ElectorMigration.migration_status == db_status)

    # Debug: Print the SQL being generated
    print(f"\n🔍 Final SQL Query (approx):")
    try:
        print(str(query))
    except:
        print("Could not print SQL")
    
    # Execute query
    rows = query.order_by(ElectorMigration.created_at.desc()).all()
    print(f"\n✅ Query executed: {len(rows)} results found")
    
    if len(rows) == 0:
        print("❌ ZERO RESULTS - Let's diagnose step by step:")
        
        # Try querying without joins first
        print("\n1️⃣ Testing ElectorMigration query alone:")
        simple_query = db.query(ElectorMigration)
        if current_user.role in ["CEC", "EC"]:
            # CEC/EC should get all
            simple_rows = simple_query.all()
            print(f"   Simple ElectorMigration query (CEC/EC): {len(simple_rows)} results")
            for r in simple_rows[:3]:
                print(f"   - ID: {r.migration_id}, Status: {r.migration_status}")
        else:
            print(f"   Skipping - user is {current_user.role}")
        
        print("\n2️⃣ Testing the join with Elector:")
        # Check if Elector table has matching IDs
        migration_elector_ids = db.query(ElectorMigration.elector_id).all()
        print(f"   Elector IDs in migrations: {len(migration_elector_ids)}")
        
        # Check if any of these IDs exist in Elector table
        existing_electors = 0
        for mig_elector_id in migration_elector_ids[:5]:  # Check first 5
            elector = db.query(Elector).filter(Elector.elector_id == mig_elector_id[0]).first()
            if elector:
                existing_electors += 1
        print(f"   Matching electors found: {existing_electors}")
        
        if existing_electors == 0:
            print("   ⚠️ NO MATCHING ELECTORS FOUND - this is likely the issue!")
            print("   The elector IDs in ElectorMigration don't exist in Elector table")
            print(f"   First migration elector_id: {migration_elector_ids[0][0] if migration_elector_ids else 'None'}")
            
            # Check what's in Elector table
            sample_elector = db.query(Elector).first()
            if sample_elector:
                print(f"   Sample elector in Elector table: ID={sample_elector.elector_id}, EPIC={sample_elector.epic_number}")
            else:
                print("   ⚠️ Elector table is empty!")
        
        print("\n3️⃣ Testing full query without status filter:")
        test_query = db.query(ElectorMigration, Elector, ElectorPersonalDetails)
        test_query = test_query.join(Elector, Elector.elector_id == ElectorMigration.elector_id)
        test_query = test_query.outerjoin(ElectorPersonalDetails, ElectorPersonalDetails.elector_id == Elector.elector_id)
        test_results = test_query.limit(3).all()
        print(f"   Test query results: {len(test_results)}")

    # Build response
    migrations = []
    for m, e, p in rows:
        first_name = p.first_name if p else ""
        last_name = p.last_name if p else ""
        gender = p.gender if p else ""
        dob = p.date_of_birth if p else None
        mobile = p.mobile_number if p else ""
        email = p.email_id if p else ""
        relation_type = p.relation_type if p else ""
        relation_name = p.relation_name if p else ""
        
        # Determine action permissions
        can_approve_as_source = (
            current_user.role == "RO" and 
            current_user.constituency_code == m.from_constituency and
            not m.source_ro_approved and
            m.migration_status == "PENDING"
        )
        
        can_approve_as_destination = (
            current_user.role == "RO" and 
            current_user.constituency_code == m.to_constituency and
            m.source_ro_approved and
            not m.destination_ro_approved and
            m.migration_status == "AWAITING_DESTINATION_APPROVAL"
        )
        
        can_approve_admin = current_user.role in ["CEO", "DEO", "CEC", "EC"]
        
        migration_dict = {
            "id": str(m.migration_id),
            "applicantName": f"{first_name} {last_name}".strip() or "Unknown",
            "firstName": first_name,
            "lastName": last_name,
            "gender": gender,
            "age": calculate_age(dob),
            "dateOfBirth": str(dob) if dob else None,
            "mobile": mobile,
            "email": email,
            "relationType": relation_type,
            "relationName": relation_name,
            "epicNumber": e.epic_number or "",
            "electorIdNumber": str(e.elector_id),
            "electorStatus": e.elector_status or "ACTIVE",
            "oldConstituency": m.from_constituency,
            "oldState": m.from_state,
            "oldDistrict": m.from_district,
            "oldPartNumber": m.from_part_number or "",
            "oldPollingStation": m.from_polling_station or "",
            "oldAddress": None,  # Add if you have address data
            "newConstituency": m.to_constituency,
            "newState": m.to_state,
            "newDistrict": m.to_district,
            "newPartNumber": m.to_part_number or "",
            "newPollingStation": m.to_polling_station or "",
            "appliedDate": m.created_at.strftime("%d %b %Y") if m.created_at else "",
            "completedDate": m.completed_at.strftime("%d %b %Y") if m.completed_at else None,
            "status": map_status(m.migration_status, m.source_ro_approved, m.destination_ro_approved),
            "migrationStatus": m.migration_status,
            "currentStage": stage_label(m.migration_status, m.source_ro_approved, m.destination_ro_approved),
            "isInterstate": m.from_state != m.to_state,
            
            # Approval tracking
            "sourceRoApproved": m.source_ro_approved,
            "sourceRoApprovedAt": m.source_ro_approved_at.strftime("%d %b %Y") if m.source_ro_approved_at else None,
            "sourceRoNotes": m.source_ro_notes or "",
            "destinationRoApproved": m.destination_ro_approved,
            "destinationRoApprovedAt": m.destination_ro_approved_at.strftime("%d %b %Y") if m.destination_ro_approved_at else None,
            "destinationRoNotes": m.destination_ro_notes or "",
            
            # Rejection info
            "rejectionReason": m.reason if m.migration_status == "REJECTED" else None,
            
            # Action permissions
            "canApproveAsSource": can_approve_as_source,
            "canApproveAsDestination": can_approve_as_destination,
            "canApprove": can_approve_as_source or can_approve_as_destination or can_approve_admin,
            "canReject": current_user.role in ["RO", "CEO", "DEO", "CEC", "EC"],
            "userIsSourceRo": current_user.role == "RO" and current_user.constituency_code == m.from_constituency,
            "userIsDestinationRo": current_user.role == "RO" and current_user.constituency_code == m.to_constituency,
        }
        
        migrations.append(migration_dict)
        print(f"📄 Added migration: ID={m.migration_id}, Name={migration_dict['applicantName']}")

    # Status counts
    print(f"\n📊 Calculating status counts for {current_user.role}...")
    
    if current_user.role == "RO" and current_user.constituency_code:
        # Filter by RO's constituency
        status_counts = {
            "all": db.query(ElectorMigration).filter(
                or_(
                    ElectorMigration.from_constituency == current_user.constituency_code,
                    ElectorMigration.to_constituency == current_user.constituency_code
                )
            ).count(),
            "pending": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "PENDING",
                    or_(
                        ElectorMigration.from_constituency == current_user.constituency_code,
                        ElectorMigration.to_constituency == current_user.constituency_code
                    )
                )
            ).count(),
            "partial": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "AWAITING_DESTINATION_APPROVAL",
                    or_(
                        ElectorMigration.from_constituency == current_user.constituency_code,
                        ElectorMigration.to_constituency == current_user.constituency_code
                    )
                )
            ).count(),
            "completed": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "COMPLETED",
                    or_(
                        ElectorMigration.from_constituency == current_user.constituency_code,
                        ElectorMigration.to_constituency == current_user.constituency_code
                    )
                )
            ).count(),
            "rejected": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "REJECTED",
                    or_(
                        ElectorMigration.from_constituency == current_user.constituency_code,
                        ElectorMigration.to_constituency == current_user.constituency_code
                    )
                )
            ).count()
        }
    
    elif current_user.role == "CEO" and current_user.state_code:
        # Filter by CEO's state
        status_counts = {
            "all": db.query(ElectorMigration).filter(
                or_(
                    ElectorMigration.from_state == current_user.state_code,
                    ElectorMigration.to_state == current_user.state_code
                )
            ).count(),
            "pending": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "PENDING",
                    or_(
                        ElectorMigration.from_state == current_user.state_code,
                        ElectorMigration.to_state == current_user.state_code
                    )
                )
            ).count(),
            "partial": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "AWAITING_DESTINATION_APPROVAL",
                    or_(
                        ElectorMigration.from_state == current_user.state_code,
                        ElectorMigration.to_state == current_user.state_code
                    )
                )
            ).count(),
            "completed": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "COMPLETED",
                    or_(
                        ElectorMigration.from_state == current_user.state_code,
                        ElectorMigration.to_state == current_user.state_code
                    )
                )
            ).count(),
            "rejected": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "REJECTED",
                    or_(
                        ElectorMigration.from_state == current_user.state_code,
                        ElectorMigration.to_state == current_user.state_code
                    )
                )
            ).count()
        }
    
    elif current_user.role == "DEO" and current_user.state_code and current_user.constituency_code:
        district = current_user.constituency_code
        # Filter by DEO's state and district
        status_counts = {
            "all": db.query(ElectorMigration).filter(
                or_(
                    and_(
                        ElectorMigration.from_state == current_user.state_code,
                        ElectorMigration.from_district == district
                    ),
                    and_(
                        ElectorMigration.to_state == current_user.state_code,
                        ElectorMigration.to_district == district
                    )
                )
            ).count(),
            "pending": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "PENDING",
                    or_(
                        and_(
                            ElectorMigration.from_state == current_user.state_code,
                            ElectorMigration.from_district == district
                        ),
                        and_(
                            ElectorMigration.to_state == current_user.state_code,
                            ElectorMigration.to_district == district
                        )
                    )
                )
            ).count(),
            "partial": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "AWAITING_DESTINATION_APPROVAL",
                    or_(
                        and_(
                            ElectorMigration.from_state == current_user.state_code,
                            ElectorMigration.from_district == district
                        ),
                        and_(
                            ElectorMigration.to_state == current_user.state_code,
                            ElectorMigration.to_district == district
                        )
                    )
                )
            ).count(),
            "completed": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "COMPLETED",
                    or_(
                        and_(
                            ElectorMigration.from_state == current_user.state_code,
                            ElectorMigration.from_district == district
                        ),
                        and_(
                            ElectorMigration.to_state == current_user.state_code,
                            ElectorMigration.to_district == district
                        )
                    )
                )
            ).count(),
            "rejected": db.query(ElectorMigration).filter(
                and_(
                    ElectorMigration.migration_status == "REJECTED",
                    or_(
                        and_(
                            ElectorMigration.from_state == current_user.state_code,
                            ElectorMigration.from_district == district
                        ),
                        and_(
                            ElectorMigration.to_state == current_user.state_code,
                            ElectorMigration.to_district == district
                        )
                    )
                )
            ).count()
        }
    
    else:
        # For CEC, EC, or others - show ALL counts
        print(f"   Using ALL counts for {current_user.role}")
        status_counts = {
            "all": db.query(ElectorMigration).count(),
            "pending": db.query(ElectorMigration).filter(
                ElectorMigration.migration_status == "PENDING"
            ).count(),
            "partial": db.query(ElectorMigration).filter(
                ElectorMigration.migration_status == "AWAITING_DESTINATION_APPROVAL"
            ).count(),
            "completed": db.query(ElectorMigration).filter(
                ElectorMigration.migration_status == "COMPLETED"
            ).count(),
            "rejected": db.query(ElectorMigration).filter(
                ElectorMigration.migration_status == "REJECTED"
            ).count()
        }

    print(f"\n📊 Final status counts: {status_counts}")
    print(f"📊 Migrations in response: {len(migrations)}")
    print(f"{'='*60}\n")

    return {
        "migrations": migrations,
        "statusCounts": status_counts
    }

@router.post("/workflow/{migration_id}/approve")
def approve_migration(
    migration_id: int,
    request: ApprovalRequest = ApprovalRequest(notes=""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Approve migration - two-stage RO approval"""
    
    migration = db.query(ElectorMigration).filter(
        ElectorMigration.migration_id == migration_id
    ).first()
    
    if not migration:
        raise HTTPException(404, "Migration not found")

    print(f"\n🔍 APPROVE REQUEST")
    print(f"User: {current_user.name}, Role: {current_user.role}")
    print(f"User constituency: '{current_user.constituency_code}'")
    print(f"Migration: {migration.from_constituency} → {migration.to_constituency}")
    print(f"Status: {migration.migration_status}")
    print(f"Source approved: {migration.source_ro_approved}, Dest approved: {migration.destination_ro_approved}\n")

    # RO - Two-stage approval
    if current_user.role == "RO":
        
        # Source RO approval
        if current_user.constituency_code == migration.from_constituency:
            
            if migration.source_ro_approved:
                raise HTTPException(400, "Source RO has already approved this migration")
            
            if migration.migration_status != "PENDING":
                raise HTTPException(400, f"Cannot approve: Status is {migration.migration_status}")
            
            migration.source_ro_approved = True
            migration.source_ro_approved_by = current_user.id
            migration.source_ro_approved_at = datetime.utcnow()
            migration.source_ro_notes = request.notes if request.notes else "Approved by source RO"
            migration.migration_status = "AWAITING_DESTINATION_APPROVAL"
            
            db.commit()
            print(f"✅ Source RO approved\n")
            
            return {
                "success": True,
                "message": "✅ Approved by Source RO. Awaiting Destination RO approval.",
                "stage": "source_approved"
            }
        
        # Destination RO approval
        elif current_user.constituency_code == migration.to_constituency:
            
            if not migration.source_ro_approved:
                raise HTTPException(400, "❌ Waiting for Source RO approval first")
            
            if migration.destination_ro_approved:
                raise HTTPException(400, "Destination RO has already approved")
            
            if migration.migration_status != "AWAITING_DESTINATION_APPROVAL":
                raise HTTPException(400, f"Cannot approve: Status is {migration.migration_status}")
            
            migration.destination_ro_approved = True
            migration.destination_ro_approved_by = current_user.id
            migration.destination_ro_approved_at = datetime.utcnow()
            migration.destination_ro_notes = request.notes if request.notes else "Approved by destination RO"
            migration.migration_status = "COMPLETED"
            migration.completed_at = datetime.utcnow()
            
            db.commit()
            print(f"✅ Destination RO approved - COMPLETED\n")
            
            return {
                "success": True,
                "message": "🎉 Migration completed! Both ROs approved.",
                "stage": "completed"
            }
        
        else:
            raise HTTPException(
                403, 
                f"You are RO of '{current_user.constituency_code}'. This migration is between '{migration.from_constituency}' and '{migration.to_constituency}'."
            )
    
    # CEO/DEO/CEC - Administrative override
    elif current_user.role in ["CEO", "DEO", "CEC", "EC"]:
        
        if migration.migration_status == "PENDING":
            migration.source_ro_approved = True
            migration.source_ro_approved_by = current_user.id
            migration.source_ro_approved_at = datetime.utcnow()
            migration.source_ro_notes = f"Approved by {current_user.role}"
            migration.migration_status = "AWAITING_DESTINATION_APPROVAL"
            message = f"✅ Moved to 'Awaiting Destination Approval' by {current_user.role}"
            
        elif migration.migration_status == "AWAITING_DESTINATION_APPROVAL":
            migration.destination_ro_approved = True
            migration.destination_ro_approved_by = current_user.id
            migration.destination_ro_approved_at = datetime.utcnow()
            migration.destination_ro_notes = f"Approved by {current_user.role}"
            migration.migration_status = "COMPLETED"
            migration.completed_at = datetime.utcnow()
            message = f"🎉 Migration completed by {current_user.role}"
        
        elif migration.migration_status == "REJECTED":
            raise HTTPException(400, "Cannot approve rejected migration")
        elif migration.migration_status == "COMPLETED":
            raise HTTPException(400, "Already completed")
        else:
            raise HTTPException(400, f"Cannot approve: Status is {migration.migration_status}")
        
        db.commit()
        print(f"✅ {current_user.role} approved\n")
        
        return {"success": True, "message": message}
    
    else:
        raise HTTPException(403, f"Role '{current_user.role}' cannot approve migrations")


@router.post("/workflow/{migration_id}/reject")
def reject_migration(
    migration_id: int,
    reason: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Reject migration with reason"""
    
    if not reason or len(reason.strip()) < 10:
        raise HTTPException(400, "Rejection reason must be at least 10 characters")
    
    migration = db.query(ElectorMigration).filter(
        ElectorMigration.migration_id == migration_id
    ).first()
    
    if not migration:
        raise HTTPException(404, "Migration not found")
    
    if migration.migration_status == "COMPLETED":
        raise HTTPException(400, "Cannot reject completed migration")
    
    if migration.migration_status == "REJECTED":
        raise HTTPException(400, "Already rejected")

    # Permission check
    if current_user.role == "RO":
        if (current_user.constituency_code != migration.from_constituency and 
            current_user.constituency_code != migration.to_constituency):
            raise HTTPException(403, f"You can only reject migrations for '{current_user.constituency_code}'")
    elif current_user.role not in ["CEO", "DEO", "CEC", "EC"]:
        raise HTTPException(403, "No permission to reject")

    # Reject
    migration.migration_status = "REJECTED"
    migration.reason = f"Rejected by {current_user.role} ({current_user.name}): {reason}"
    migration.completed_at = datetime.utcnow()
    
    db.commit()
    print(f"❌ Migration {migration_id} rejected by {current_user.name}\n")

    return {"success": True, "message": "Migration rejected successfully"}