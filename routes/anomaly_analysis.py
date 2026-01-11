from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from auth.dependencies import get_current_user
from models.user import User
from datetime import datetime, timedelta
import random

router = APIRouter(prefix="/anomaly-analysis", tags=["Anomaly Analysis"])

@router.get("")
def get_anomaly_analysis(
    category: str = Query(default="all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get anomaly analysis data for suspicious voters
    For prototype: returns mock data with realistic patterns
    """
    
    # Define anomaly categories
    categories = [
        {"id": "all", "label": "All Anomalies", "count": 1247},
        {"id": "duplicate", "label": "Duplicate Entries", "count": 423},
        {"id": "age", "label": "Age Concerns", "count": 156},
        {"id": "address", "label": "Address Anomalies", "count": 289},
        {"id": "photo", "label": "Photo Mismatches", "count": 198},
        {"id": "demographic", "label": "Demographic Inconsistencies", "count": 181}
    ]
    
    # Generate mock records based on category
    all_records = generate_mock_anomaly_records()
    
    # Filter by category
    if category != "all":
        filtered_records = [r for r in all_records if category in [t.lower().replace(" concern", "").replace("s", "") for t in r["anomalyTypes"]]]
    else:
        filtered_records = all_records
    
    # Calculate summary metrics
    high_severity = len([r for r in filtered_records if r["severity"] == "High"])
    medium_severity = len([r for r in filtered_records if r["severity"] == "Medium"])
    
    return {
        "totalFlagged": len(filtered_records),
        "highSeverity": high_severity,
        "mediumSeverity": medium_severity,
        "anomalyCategories": len(categories) - 1,  # Exclude "all"
        "categories": categories,
        "records": filtered_records
    }


def generate_mock_anomaly_records():
    """Generate realistic mock anomaly data"""
    
    states = ["Maharashtra", "Karnataka", "Tamil Nadu", "Delhi", "West Bengal"]
    districts = {
        "Maharashtra": ["Mumbai", "Pune", "Nagpur"],
        "Karnataka": ["Bangalore", "Mysore", "Mangalore"],
        "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai"],
        "Delhi": ["New Delhi", "South Delhi", "East Delhi"],
        "West Bengal": ["Kolkata", "Howrah", "Darjeeling"]
    }
    
    constituencies = [
        "Andheri West", "Bandra East", "Koramangala", "Indiranagar",
        "T Nagar", "Anna Nagar", "Connaught Place", "Hauz Khas"
    ]
    
    first_names = ["Rajesh", "Priya", "Amit", "Sneha", "Vikram", "Anita", "Suresh", "Deepa", "Ravi", "Meera"]
    last_names = ["Kumar", "Sharma", "Patel", "Reddy", "Singh", "Desai", "Verma", "Nair", "Gupta", "Iyer"]
    
    anomaly_types_options = [
        ["Duplicate Entry", "Address Anomaly"],
        ["Age Concern"],
        ["Photo Mismatch", "Demographic Inconsistency"],
        ["Address Anomaly"],
        ["Duplicate Entry"],
        ["Demographic Inconsistency", "Age Concern"]
    ]
    
    severities = ["High", "Medium", "Low"]
    sources = [
        "Electoral Roll Cleanup",
        "Eligibility Verification",
        "Cross-State Deduplication"
    ]
    
    records = []
    
    for i in range(50):  # Generate 50 mock records
        state = random.choice(states)
        district = random.choice(districts[state])
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        anomaly_types = random.choice(anomaly_types_options)
        severity = random.choice(severities)
        
        # Generate anomaly details based on types
        anomaly_details = []
        for anomaly_type in anomaly_types:
            if "Duplicate" in anomaly_type:
                detail = {
                    "type": "Duplicate Entry Detection",
                    "severity": severity,
                    "description": f"Potential duplicate record found with similar name and DOB in {random.choice(constituencies)}",
                    "additionalInfo": "Match confidence: 87%. Manual verification required.",
                    "detectionDate": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
                }
            elif "Age" in anomaly_type:
                detail = {
                    "type": "Age Verification Concern",
                    "severity": severity,
                    "description": f"Reported age ({random.randint(150, 180)} years) exceeds statistical norm",
                    "additionalInfo": "DOB may require verification against supporting documents.",
                    "detectionDate": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
                }
            elif "Address" in anomaly_type:
                detail = {
                    "type": "Address Inconsistency",
                    "severity": severity,
                    "description": "Multiple voters registered at the same address with different surnames",
                    "additionalInfo": f"Total {random.randint(8, 25)} voters registered at this location.",
                    "detectionDate": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
                }
            elif "Photo" in anomaly_type:
                detail = {
                    "type": "Photo Verification Alert",
                    "severity": severity,
                    "description": "Photo quality below acceptable threshold for facial recognition",
                    "additionalInfo": "Image resolution: 72 DPI (minimum required: 200 DPI). Re-submission recommended.",
                    "detectionDate": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
                }
            else:  # Demographic
                detail = {
                    "type": "Demographic Data Inconsistency",
                    "severity": severity,
                    "description": "Gender field inconsistent across multiple records for same EPIC number",
                    "additionalInfo": "Cross-reference with Form 6/8 required.",
                    "detectionDate": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
                }
            
            anomaly_details.append(detail)
        
        record = {
            "id": f"ANM{str(i+1).zfill(6)}",
            "voterId": f"ABC{random.randint(1000000, 9999999)}",
            "voterName": f"{first_name} {last_name}",
            "constituency": random.choice(constituencies),
            "district": district,
            "state": state,
            "anomalyTypes": anomaly_types,
            "severity": severity,
            "sourceClassification": random.choice(sources),
            "lastReviewed": (datetime.now() - timedelta(days=random.randint(1, 60))).strftime("%d %b %Y"),
            "dateOfBirth": f"{random.randint(1, 28)}/{random.randint(1, 12)}/{random.randint(1940, 2005)}",
            "age": random.randint(18, 85),
            "address": f"House No. {random.randint(1, 500)}, {random.choice(['MG Road', 'Park Street', 'Main Road', 'Station Road'])}, {district}",
            "relativeInfo": f"S/O {random.choice(first_names)} {last_name}",
            "anomalyDetails": anomaly_details
        }
        
        records.append(record)
    
    return records