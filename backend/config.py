import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv(override=True)

database_url = os.getenv("DATABASE_URL", "sqlite:///app.db")

if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://",
        "postgresql+psycopg2://",
        1
    )
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1
    )


class Config:
    SECRET_KEY = JWT_SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "dev-only-secret-change-before-deploying"
    )

    SQLALCHEMY_DATABASE_URI = database_url

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    MAX_CONTENT_LENGTH = 1024 * 1024