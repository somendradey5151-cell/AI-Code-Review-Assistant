import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv(override=True)


class Config:
    SECRET_KEY = JWT_SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-before-deploying")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///app.db").replace("postgres://", "postgresql://", 1)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 1024 * 1024
