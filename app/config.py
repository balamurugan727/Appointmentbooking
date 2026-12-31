from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Appointment Booking Management System"
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "appointment_booking"
    jwt_secret: str = "CHANGE_THIS_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 7
    admin_name: str = "System Admin"
    admin_email: str = "admin@example.com"
    admin_password: str = "ChangeMe123!"
    upload_dir: str = "uploads"
    max_upload_mb: int = 2
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
