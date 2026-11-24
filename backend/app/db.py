import os
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine

# Locally and in tests: a SQLite file. Deployed: a Postgres URL (Neon), e.g.
# postgresql://user:password@host/db?sslmode=require (psycopg 3 is the driver)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/booknest.db")


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        # FastAPI may use the connection from another thread than the one that made it
        return create_engine(url, connect_args={"check_same_thread": False})
    # Neon closes idle connections when it scales to zero: test each one before use
    return create_engine(url, pool_pre_ping=True)


engine = make_engine(DATABASE_URL)


def create_db_and_tables() -> None:
    if engine.dialect.name == "sqlite":
        db_file = engine.url.database  # e.g. "./data/booknest.db"; None for in-memory
        if db_file:
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
