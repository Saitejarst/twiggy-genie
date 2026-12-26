
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent

# Use PostgreSQL in the cloud; SQLite locally.
DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    # Render/Supabase PostgreSQL connection
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql://", 1
    )
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://", "postgresql+psycopg://", 1
    ) if DATABASE_URL.startswith("postgresql://") else DATABASE_URL

    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True
    )
else:
    # Local development database
    DATABASE_PATH = BASE_DIR / "twiggy.db"
    DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
