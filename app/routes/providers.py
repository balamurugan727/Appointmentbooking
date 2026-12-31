from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from bson import ObjectId
from pathlib import Path
from app.database import db
from app.config import settings
from app.dependencies.auth import allow_roles, get_current_user
from app.schemas.common import ProviderIn, public_doc
router = APIRouter(prefix="/api/providers", tags=["Providers"])

@router.post("", status_code=201)
def create_provider(data: ProviderIn, admin=Depends(allow_roles("admin"))):
    for sid in data.service_ids:
        try: valid = db.services.find_one({"_id": ObjectId(sid), "status": "active"})
        except Exception: valid = None
        if not valid: raise HTTPException(400, f"Invalid service ID: {sid}")
    user = db.users.find_one({"_id": ObjectId(admin["id"]), "role": "admin"})
    doc = {"user_id": "", "name": data.name, "service_ids": data.service_ids, "profile_image": "", "status": "active", "created_at": datetime.now(timezone.utc)}
    result = db.providers.insert_one(doc)
    return {"id": str(result.inserted_id), "message": "Provider created"}

@router.get("")
def list_providers(user=Depends(get_current_user)):
    return [public_doc(x) for x in db.providers.find({"status": "active"})]

@router.get("/{provider_id}")
def get_provider(provider_id: str, user=Depends(get_current_user)):
    try: doc = db.providers.find_one({"_id": ObjectId(provider_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "Provider not found")
    return public_doc(doc)

@router.put("/{provider_id}")
def update_provider(provider_id: str, data: ProviderIn, user=Depends(get_current_user)):
    try: doc = db.providers.find_one({"_id": ObjectId(provider_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "Provider not found")
    if user["role"] != "admin" and doc.get("user_id") != user["id"]: raise HTTPException(403, "Forbidden")
    if user["role"] not in ("admin", "provider"): raise HTTPException(403, "Forbidden")
    result = db.providers.update_one({"_id": ObjectId(provider_id)}, {"$set": data.model_dump()})
    return {"message": "Provider updated"}

@router.delete("/{provider_id}")
def delete_provider(provider_id: str, admin=Depends(allow_roles("admin"))):
    try: result = db.providers.delete_one({"_id": ObjectId(provider_id)})
    except Exception: raise HTTPException(400, "Invalid provider ID")
    if not result.deleted_count: raise HTTPException(404, "Provider not found")
    return {"message": "Provider deleted"}

@router.post("/{provider_id}/profile-image")
async def upload_image(provider_id: str, file: UploadFile = File(...), user=Depends(allow_roles("provider", "admin"))):
    allowed = {".jpg", ".jpeg", ".png", ".webp"}
    ext = Path(file.filename or "").suffix.lower()
    if ext not in allowed: raise HTTPException(400, "Only jpg, jpeg, png and webp files are allowed")
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "File too large")
    Path(settings.upload_dir).mkdir(exist_ok=True)
    safe_name = f"{provider_id}_{int(datetime.now().timestamp())}{ext}"
    Path(settings.upload_dir, safe_name).write_bytes(content)
    db.providers.update_one({"_id": ObjectId(provider_id)}, {"$set": {"profile_image": f"/uploads/{safe_name}"}})
    return {"profile_image": f"/uploads/{safe_name}"}
