from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from app.database import db
from app.schemas.common import RegisterIn, LoginIn
from app.utils.security import hash_password, verify_password, create_token, decode_token
from app.config import settings
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

def tokens(user):
    return {"access_token": create_token(str(user["_id"]), user["role"]), "refresh_token": create_token(str(user["_id"]), user["role"], "refresh"), "token_type": "bearer", "role": user["role"]}

@router.post("/register", status_code=201)
def register(data: RegisterIn):
    if db.users.find_one({"email": data.email.lower()}):
        raise HTTPException(409, "Email already registered")
    user = {"name": data.name, "email": data.email.lower(), "password": hash_password(data.password), "role": data.role, "phone": data.phone, "status": "active"}
    result = db.users.insert_one(user)
    user["_id"] = result.inserted_id
    if user["role"] == "provider":
        db.providers.insert_one({
            "user_id": str(result.inserted_id),
            "name": user["name"],
            "service_ids": [],
            "profile_image": "",
            "status": "active",
        })
    user.pop("password")
    return {"message": "Registration successful", "user_id": str(result.inserted_id), "role": user["role"]}

def login_role(data: LoginIn, expected_role: str):
    user = db.users.find_one({"email": data.email.lower()})
    if not user or not verify_password(data.password, user["password"]):
        raise HTTPException(401, "Invalid email or password")
    if user["role"] != expected_role:
        raise HTTPException(403, f"This login is only for {expected_role}s")
    if user.get("status") != "active":
        raise HTTPException(403, "Account is inactive")
    return tokens(user)

@router.post("/login/customer")
def customer_login(data: LoginIn): return login_role(data, "customer")

@router.post("/login/provider")
def provider_login(data: LoginIn): return login_role(data, "provider")

@router.post("/login/admin")
def admin_login(data: LoginIn): return login_role(data, "admin")

@router.post("/refresh")
def refresh(payload: dict):
    try:
        decoded = decode_token(payload["refresh_token"])
        if decoded.get("type") != "refresh": raise ValueError()
        user = db.users.find_one({"_id": ObjectId(decoded["sub"]), "status": "active"})
        if not user: raise ValueError()
        return {"access_token": create_token(str(user["_id"]), user["role"]), "token_type": "bearer"}
    except Exception:
        raise HTTPException(401, "Invalid or expired refresh token")

@router.post("/logout")
def logout(user=Depends(get_current_user)):
    # Stateless JWT logout: client must discard access and refresh tokens.
    return {"message": "Logged out. Discard both tokens on the client."}

@router.get("/me")
def me(user=Depends(get_current_user)): return user
