from fastapi import APIRouter, Depends, HTTPException, Query
from bson import ObjectId
from app.database import db
from app.dependencies.auth import allow_roles, get_current_user
from app.schemas.common import UserUpdate, public_doc

router = APIRouter(prefix="/api/users", tags=["Users"])

@router.get("")
def users(search: str = "", page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), admin=Depends(allow_roles("admin"))):
    query = {"$or": [{"name": {"$regex": search, "$options": "i"}}, {"email": {"$regex": search, "$options": "i"}}]} if search else {}
    total = db.users.count_documents(query)
    rows = [public_doc(x) for x in db.users.find(query).skip((page-1)*limit).limit(limit)]
    return {"items": rows, "total": total, "page": page, "limit": limit}

@router.get("/{user_id}")
def get_user(user_id: str, user=Depends(get_current_user)):
    if user["role"] != "admin" and user["id"] != user_id: raise HTTPException(403, "Forbidden")
    try: doc = db.users.find_one({"_id": ObjectId(user_id)})
    except Exception: doc = None
    if not doc: raise HTTPException(404, "User not found")
    return public_doc(doc)

@router.put("/{user_id}")
def update_user(user_id: str, data: UserUpdate, user=Depends(get_current_user)):
    if user["role"] != "admin" and user["id"] != user_id: raise HTTPException(403, "Forbidden")
    changes = data.model_dump(exclude_unset=True)
    if user["role"] != "admin": changes.pop("status", None)
    if not changes: raise HTTPException(400, "No fields to update")
    try: result = db.users.update_one({"_id": ObjectId(user_id)}, {"$set": changes})
    except Exception: raise HTTPException(400, "Invalid user ID")
    if not result.matched_count: raise HTTPException(404, "User not found")
    return {"message": "User updated"}

@router.delete("/{user_id}")
def delete_user(user_id: str, admin=Depends(allow_roles("admin"))):
    try: result = db.users.delete_one({"_id": ObjectId(user_id)})
    except Exception: raise HTTPException(400, "Invalid user ID")
    if not result.deleted_count: raise HTTPException(404, "User not found")
    return {"message": "User deleted"}
