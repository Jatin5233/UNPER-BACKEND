from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case, desc, and_
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel

from database import get_db
from auth.dependencies import get_current_user
from models.user import User
from models.review_queue import ReviewQueue as EligibilityReviewQueue
from models.elector import Elector
from models.elector_personal_details import ElectorPersonalDetails
from models.elector_address import ElectorAddress
from models.elector_migration import ElectorMigration
from models.audit_log import AuditLog

router = APIRouter(prefix="/dashboard/ero", tags=["ERO Dashboard"])


class CardStats(BaseModel):
    totalElectors: int
    pendingApplications: int
    todaysVerifications: int
    rejectedApplications: int


class RecentApplication(BaseModel):
    id: int
    applicantName: str
    formType: str
    applicationDate: str
    status: str
    constituency: str
    mobile: str


class VerificationQueueItem(BaseModel):
    id: int
    applicantName: str
    formType: str
    submittedDate: str
    priority: str
    constituency: str


class ConstituencyStat(BaseModel):
    constituency: str
    totalElectors: int
    pending: int
    verified: int


class ERODashboardResponse(BaseModel):
    cards: CardStats
    recentApplications: List[RecentApplication]
    verificationQueue: List[VerificationQueueItem]
    constituencyStats: List[ConstituencyStat]


class VerifyApplicationRequest(BaseModel):
    notes: Optional[str] = None


class RejectApplicationRequest(BaseModel):
    reason: str


def calculate_age(dob: date | None) -> int:
    if not dob:
        return 0
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


@router.get("", response_model=ERODashboardResponse)
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get ERO Dashboard data"""
    
    # Card Stats
    total_electors = db.query(func.count(Elector.elector_id)).scalar() or 0

    pending = db.query(func.count(EligibilityReviewQueue.id))\
        .filter(EligibilityReviewQueue.review_status == "PENDING").scalar() or 0

    today = date.today()
    todays_verifications = db.query(func.count(EligibilityReviewQueue.id))\
        .filter(
            EligibilityReviewQueue.review_status == "VERIFIED",
            func.date(EligibilityReviewQueue.assigned_date) == today
        ).scalar() or 0

    rejected = db.query(func.count(EligibilityReviewQueue.id))\
        .filter(EligibilityReviewQueue.review_status == "REJECTED").scalar() or 0

    # Recent Applications
    recent = (
        db.query(EligibilityReviewQueue, ElectorPersonalDetails, ElectorAddress)
        .join(
            ElectorPersonalDetails, 
            EligibilityReviewQueue.elector_id == ElectorPersonalDetails.elector_id
        )
        .outerjoin(
            ElectorAddress,
            and_(
                EligibilityReviewQueue.elector_id == ElectorAddress.elector_id,
                ElectorAddress.address_type == "PERMANENT"
            )
        )
        .order_by(desc(EligibilityReviewQueue.assigned_date))
        .limit(20)
        .all()
    )

    status_map = {
        "PENDING": "pending",
        "VERIFIED": "verified",
        "REJECTED": "rejected"
    }

    recent_apps = []
    for q, pd, addr in recent:
        recent_apps.append(RecentApplication(
            id=q.id,
            applicantName=pd.full_name if pd else "N/A",
            formType=q.identification_type or "Form-6",
            applicationDate=q.assigned_date.date().isoformat() if q.assigned_date else date.today().isoformat(),
            status=status_map.get(q.review_status, "pending"),
            constituency=addr.assembly_constituency if addr else "N/A",
            mobile=pd.mobile_number if pd and pd.mobile_number else "N/A"
        ))

    # Verification Queue (Pending Items)
    queue_items = (
        db.query(EligibilityReviewQueue, ElectorPersonalDetails, ElectorAddress)
        .join(
            ElectorPersonalDetails, 
            EligibilityReviewQueue.elector_id == ElectorPersonalDetails.elector_id
        )
        .outerjoin(
            ElectorAddress,
            and_(
                EligibilityReviewQueue.elector_id == ElectorAddress.elector_id,
                ElectorAddress.address_type == "PERMANENT"
            )
        )
        .filter(EligibilityReviewQueue.review_status == "PENDING")
        .order_by(EligibilityReviewQueue.assigned_date)
        .limit(10)
        .all()
    )

    verification_queue = []
    for q, pd, addr in queue_items:
        verification_queue.append(VerificationQueueItem(
            id=q.id,
            applicantName=pd.full_name if pd else "N/A",
            formType=q.identification_type or "Form-6",
            submittedDate=q.assigned_date.date().isoformat() if q.assigned_date else date.today().isoformat(),
            priority="high" if q.review_status == "PENDING" else "medium",
            constituency=addr.assembly_constituency if addr else "N/A"
        ))

    # Constituency Stats
    constituency_rows = (
        db.query(
            ElectorAddress.assembly_constituency,
            func.count(Elector.elector_id).label('total'),
            func.sum(
                case(
                    (EligibilityReviewQueue.review_status == "PENDING", 1),
                    else_=0
                )
            ).label('pending'),
            func.sum(
                case(
                    (EligibilityReviewQueue.review_status == "VERIFIED", 1),
                    else_=0
                )
            ).label('verified')
        )
        .join(Elector, ElectorAddress.elector_id == Elector.elector_id)
        .outerjoin(EligibilityReviewQueue, Elector.elector_id == EligibilityReviewQueue.elector_id)
        .filter(ElectorAddress.address_type == "PERMANENT")
        .group_by(ElectorAddress.assembly_constituency)
        .limit(10)
        .all()
    )

    constituency_stats = []
    for row in constituency_rows:
        constituency_stats.append(ConstituencyStat(
            constituency=row[0] if row[0] else "N/A",
            totalElectors=row[1] or 0,
            pending=row[2] or 0,
            verified=row[3] or 0
        ))

    return ERODashboardResponse(
        cards=CardStats(
            totalElectors=total_electors,
            pendingApplications=pending,
            todaysVerifications=todays_verifications,
            rejectedApplications=rejected
        ),
        recentApplications=recent_apps,
        verificationQueue=verification_queue,
        constituencyStats=constituency_stats
    )


@router.post("/applications/{application_id}/verify")
def verify_application(
    application_id: int,
    request: VerifyApplicationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Verify an application"""
    
    queue = db.query(EligibilityReviewQueue).filter(
        EligibilityReviewQueue.id == application_id
    ).first()
    
    if not queue:
        raise HTTPException(404, "Application not found")

    # Update status
    queue.review_status = "VERIFIED"
    queue.assigned_date = datetime.utcnow()
    queue.remarks = request.notes

    # Create audit log
    try:
        audit_entry = AuditLog(
            entity_name="EligibilityReviewQueue",
            entity_id=str(queue.id),
            operation="VERIFY",
            performed_by_id=current_user.id,
            operation_time=datetime.utcnow(),
            data_hash=f"Verified by {current_user.name}: {request.notes or 'No notes'}"
        )
        db.add(audit_entry)
    except Exception as e:
        print(f"Warning: Could not create audit log: {e}")

    db.commit()
    return {"success": True, "message": "Application verified successfully"}


@router.post("/applications/{application_id}/reject")
def reject_application(
    application_id: int,
    request: RejectApplicationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Reject an application"""
    
    if len(request.reason.strip()) < 10:
        raise HTTPException(400, "Reason must be at least 10 characters")

    queue = db.query(EligibilityReviewQueue).filter(
        EligibilityReviewQueue.id == application_id
    ).first()
    
    if not queue:
        raise HTTPException(404, "Application not found")

    # Update status
    queue.review_status = "REJECTED"
    queue.assigned_date = datetime.utcnow()
    queue.remarks = request.reason

    # Create audit log
    try:
        audit_entry = AuditLog(
            entity_name="EligibilityReviewQueue",
            entity_id=str(queue.id),
            operation="REJECT",
            performed_by_id=current_user.id,
            operation_time=datetime.utcnow(),
            data_hash=f"Rejected by {current_user.name}: {request.reason}"
        )
        db.add(audit_entry)
    except Exception as e:
        print(f"Warning: Could not create audit log: {e}")

    db.commit()
    return {"success": True, "message": "Application rejected successfully"}


@router.get("/applications/{application_id}")
def get_application_detail(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed information about an application"""
    
    result = (
        db.query(EligibilityReviewQueue, ElectorPersonalDetails, ElectorAddress)
        .join(
            ElectorPersonalDetails,
            EligibilityReviewQueue.elector_id == ElectorPersonalDetails.elector_id
        )
        .outerjoin(
            ElectorAddress,
            and_(
                EligibilityReviewQueue.elector_id == ElectorAddress.elector_id,
                ElectorAddress.address_type == "PERMANENT"
            )
        )
        .filter(EligibilityReviewQueue.id == application_id)
        .first()
    )
    
    if not result:
        raise HTTPException(404, "Application not found")
    
    queue, personal, address = result
    
    return {
        "id": queue.id,
        "applicantName": personal.full_name if personal else "N/A",
        "formType": queue.identification_type or "Form-6",
        "status": queue.review_status,
        "submittedDate": queue.assigned_date.isoformat() if queue.assigned_date else None,
        "constituency": address.assembly_constituency if address else "N/A",
        "mobile": personal.mobile_number if personal else "N/A",
        "email": personal.email_id if personal else "N/A",
        "address": {
            "line1": address.address_line_1 if address else "N/A",
            "line2": address.address_line_2 if address else "",
            "district": address.district_name if address else "N/A",
            "state": address.state_name if address else "N/A"
        },
        "remarks": queue.remarks
    }