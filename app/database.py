from pymongo import MongoClient, ASCENDING
from app.config import settings

client = MongoClient(settings.mongodb_url, serverSelectionTimeoutMS=5000)
db = client[settings.database_name]

def init_indexes():
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.appointments.create_index(
        [("provider_id", ASCENDING), ("appointment_date", ASCENDING), ("start_time", ASCENDING)],
        unique=True,
        partialFilterExpression={"status": {"$in": ["pending", "confirmed"]}},
        name="unique_active_provider_slot",
    )
    db.availability.create_index([("provider_id", ASCENDING), ("available_date", ASCENDING)])
    db.services.create_index([("service_name", ASCENDING)], unique=True)
