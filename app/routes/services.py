from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from app.database import db
from app.dependencies.auth import allow_roles, get_current_user
from app.schemas.common import ServiceIn, public_doc
router = APIRouter(prefix="/api/services", tags=["Services"])

@router.post("", status_code=201)
def create_service(data: ServiceIn, admin=Depends(allow_roles("admin"))):
    doc = data.model_dump(); doc["created_at"] = datetime.now(timezone.utc)
    try: result = db.services.insert_one(doc)
    except Exception: raise HTTPException(409, "Service name already exists")
    return {"id": str(result.inserted_id), "message": "Service created"}

@router.get("")
def list_services(active_only: bool = True, user=Depends(get_current_user)):
    q = {"status": "active"} if active_only and user["role"] != "admin" else {}
    return [public_doc(x) for x in db.services.find(q)]

@router.get("/{service_id}")
def get_service(service_id: str, user=Depends(get_current_user)):
    try: doc = db.services.find_one({"_id": ObjectId(service_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "Service not found")
    return public_doc(doc)

@router.put("/{service_id}")
def update_service(service_id: str, data: ServiceIn, admin=Depends(allow_roles("admin"))):
    try: result = db.services.update_one({"_id": ObjectId(service_id)}, {"$set": data.model_dump()})
    except Exception: raise HTTPException(400, "Invalid service ID")
    if not result.matched_count: raise HTTPException(404, "Service not found")
    return {"message": "Service updated"}

@router.delete("/{service_id}")
def delete_service(service_id: str, admin=Depends(allow_roles("admin"))):
    try: result = db.services.delete_one({"_id": ObjectId(service_id)})
    except Exception: raise HTTPException(400, "Invalid service ID")
    if not result.deleted_count: raise HTTPException(404, "Service not found")
    return {"message": "Service deleted"}
