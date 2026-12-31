from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from app.database import db
from app.dependencies.auth import allow_roles, get_current_user
from app.schemas.common import AppointmentIn, StatusIn, public_doc
router = APIRouter(prefix="/api/appointments", tags=["Appointments"])

def notify(message: str):
    # Placeholder background notification hook; connect email/SMS provider here.
    print(f"[NOTIFICATION] {message}")

@router.post("", status_code=201)
def book(data: AppointmentIn, background: BackgroundTasks, user=Depends(allow_roles("customer"))):
    try:
        day = date.fromisoformat(data.appointment_date)
        start = datetime.strptime(data.start_time, "%H:%M").time()
        end = datetime.strptime(data.end_time, "%H:%M").time()
        if start >= end: raise ValueError()
        provider = db.providers.find_one({"_id": ObjectId(data.provider_id), "status": "active"})
        service = db.services.find_one({"_id": ObjectId(data.service_id), "status": "active"})
    except Exception: raise HTTPException(400, "Invalid IDs, date or time format")
    if not provider: raise HTTPException(404, "Provider not found")
    if not service: raise HTTPException(404, "Service not found")
    if data.service_id not in provider.get("service_ids", []): raise HTTPException(400, "Provider does not offer this service")
    available = db.availability.find_one({"provider_id": data.provider_id, "available_date": day.isoformat(), "start_time": {"$lte": data.start_time}, "end_time": {"$gte": data.end_time}, "status": "available"})
    if not available: raise HTTPException(400, "Requested date/time is not available")
    doc = {"customer_id": user["id"], "provider_id": data.provider_id, "service_id": data.service_id, "appointment_date": day.isoformat(), "start_time": data.start_time, "end_time": data.end_time, "status": "pending", "reason": "", "created_at": datetime.now(timezone.utc)}
    try: result = db.appointments.insert_one(doc)
    except DuplicateKeyError: raise HTTPException(409, detail={"success": False, "message": "This appointment slot is already booked."})
    background.add_task(notify, f"Appointment {result.inserted_id} booking request received")
    return {"id": str(result.inserted_id), "status": "pending", "message": "Appointment booked"}

@router.get("")
def list_appointments(status: str | None = None, appointment_date: str | None = None, search: str = "", page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), user=Depends(get_current_user)):
    q = {}
    if user["role"] == "customer": q["customer_id"] = user["id"]
    elif user["role"] == "provider":
        p = db.providers.find_one({"user_id": user["id"]})
        q["provider_id"] = str(p["_id"]) if p else "__none__"
    if status: q["status"] = status
    if appointment_date: q["appointment_date"] = appointment_date
    if search:
        q["$or"] = [{"customer_id": {"$regex": search, "$options": "i"}}, {"provider_id": {"$regex": search, "$options": "i"}}]
    total = db.appointments.count_documents(q)
    rows = [public_doc(x) for x in db.appointments.find(q).sort("appointment_date", 1).skip((page-1)*limit).limit(limit)]
    return {"items": rows, "total": total, "page": page, "limit": limit}

@router.get("/{appointment_id}")
def get_appointment(appointment_id: str, user=Depends(get_current_user)):
    try: doc = db.appointments.find_one({"_id": ObjectId(appointment_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "Appointment not found")
    if user["role"] == "customer" and doc["customer_id"] != user["id"]: raise HTTPException(403, "Forbidden")
    if user["role"] == "provider":
        p = db.providers.find_one({"user_id": user["id"]})
        if not p or doc["provider_id"] != str(p["_id"]): raise HTTPException(403, "Forbidden")
    return public_doc(doc)

@router.put("/{appointment_id}")
def update_appointment(appointment_id: str, data: AppointmentIn, user=Depends(allow_roles("customer", "admin"))):
    try: doc = db.appointments.find_one({"_id": ObjectId(appointment_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "Appointment not found")
    if user["role"] == "customer" and doc["customer_id"] != user["id"]: raise HTTPException(403, "Forbidden")
    if doc["status"] not in ("pending",): raise HTTPException(400, "Only pending appointments can be edited")
    changes = data.model_dump()
    db.appointments.update_one({"_id": doc["_id"]}, {"$set": changes})
    return {"message": "Appointment updated"}

@router.patch("/{appointment_id}/status")
def update_status(appointment_id: str, data: StatusIn, background: BackgroundTasks, user=Depends(get_current_user)):
    try: doc = db.appointments.find_one({"_id": ObjectId(appointment_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "Appointment not found")
    if user["role"] == "customer":
        if doc["customer_id"] != user["id"] or data.status != "cancelled": raise HTTPException(403, "Customer can only cancel own booking")
    elif user["role"] == "provider":
        p = db.providers.find_one({"user_id": user["id"]})
        if not p or doc["provider_id"] != str(p["_id"]) or data.status not in ("confirmed", "rejected", "completed"): raise HTTPException(403, "Forbidden")
    elif user["role"] != "admin": raise HTTPException(403, "Forbidden")
    db.appointments.update_one({"_id": doc["_id"]}, {"$set": {"status": data.status, "reason": data.reason}})
    background.add_task(notify, f"Appointment {appointment_id} status changed to {data.status}")
    return {"message": "Appointment status updated", "status": data.status}

@router.delete("/{appointment_id}")
def cancel_appointment(appointment_id: str, user=Depends(get_current_user)):
    return update_status(appointment_id, StatusIn(status="cancelled"), BackgroundTasks(), user)
