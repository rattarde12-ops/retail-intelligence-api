import os
from collections.abc import Generator
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


env_file = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_file)

database_url = os.getenv("DATABASE_URL")
if not database_url or not database_url.strip():
    raise RuntimeError(
        "DATABASE_URL is missing. Set it in the project .env file or environment."
    )

engine = create_engine(database_url.strip())
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
