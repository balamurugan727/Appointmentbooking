from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import db, client, init_indexes
from app.utils.security import hash_password
from app.middleware.logging import request_logging
from app.routes import auth, users, services, providers, availability, appointments

@asynccontextmanager
async def lifespan(app: FastAPI):
    client.admin.command("ping")
    init_indexes()
    if not db.users.find_one({"email": settings.admin_email.lower()}):
        db.users.insert_one({"name": settings.admin_name, "email": settings.admin_email.lower(), "password": hash_password(settings.admin_password), "role": "admin", "phone": "", "status": "active"})
    yield
    client.close()

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.middleware("http")(request_logging)
Path(settings.upload_dir).mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
for router in (auth.router, users.router, services.router, providers.router, availability.router, appointments.router):
    app.include_router(router)

@app.get("/", tags=["Health"])
def root(): return {"message": settings.app_name, "docs": "/docs"}

@app.get("/health", tags=["Health"])
def health():
    client.admin.command("ping")
    return {"status": "ok", "database": "connected"}
