from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from app.database import db
from app.dependencies.auth import allow_roles, get_current_user
from app.schemas.common import AvailabilityIn, public_doc
router = APIRouter(prefix="/api/availability", tags=["Availability"])

@router.post("", status_code=201)
def add_availability(data: AvailabilityIn, provider_id: str, user=Depends(allow_roles("provider", "admin"))):
    try:
        day = date.fromisoformat(data.available_date)
        start = datetime.strptime(data.start_time, "%H:%M").time()
        end = datetime.strptime(data.end_time, "%H:%M").time()
        if start >= end: raise ValueError()
        pid = ObjectId(provider_id)
    except Exception: raise HTTPException(400, "Use YYYY-MM-DD and HH:MM; end time must be after start time")
    if not db.providers.find_one({"_id": pid}): raise HTTPException(404, "Provider not found")
    doc = {"provider_id": provider_id, "available_date": day.isoformat(), "start_time": data.start_time, "end_time": data.end_time, "status": data.status, "created_at": datetime.now(timezone.utc)}
    result = db.availability.insert_one(doc)
    return {"id": str(result.inserted_id), "message": "Availability added"}

@router.get("/{provider_id}")
def get_availability(provider_id: str, user=Depends(get_current_user)):
    return [public_doc(x) for x in db.availability.find({"provider_id": provider_id, "status": "available"})]

@router.put("/{availability_id}")
def update_availability(availability_id: str, data: AvailabilityIn, user=Depends(allow_roles("provider", "admin"))):
    try: result = db.availability.update_one({"_id": ObjectId(availability_id)}, {"$set": data.model_dump()})
    except Exception: raise HTTPException(400, "Invalid availability ID")
    if not result.matched_count: raise HTTPException(404, "Availability not found")
    return {"message": "Availability updated"}

@router.delete("/{availability_id}")
def delete_availability(availability_id: str, user=Depends(allow_roles("provider", "admin"))):
    try: result = db.availability.delete_one({"_id": ObjectId(availability_id)})
    except Exception: raise HTTPException(400, "Invalid availability ID")
    if not result.deleted_count: raise HTTPException(404, "Availability not found")
    return {"message": "Availability deleted"}
