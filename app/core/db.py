"""SQLite persistence via SQLAlchemy.

Engine and session factory are built lazily so DATABASE_URL can come from
the environment (tests point it at a throwaway file before first use).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Generator, Optional

from sqlalchemy import DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.core.config import get_settings
from app.core.security import (
    ROLE_ADMIN,
    ROLE_ANALYST,
    ROLE_CUSTOMER,
    hash_password,
)


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    customer_id: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)


class CaseRow(Base):
    __tablename__ = "cases"

    case_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(16), nullable=False)
    transaction_id: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    complaint_json: Mapped[str] = mapped_column(Text, nullable=False)
    result_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    case_id: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    event_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")


@lru_cache
def get_engine():
    return create_engine(
        get_settings().database_url,
        connect_args={"check_same_thread": False},
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


# Synthetic seed users only. Passwords are fictional and stored hashed.
SEED_USERS = [
    ("customer1", "Cust1-Pass!", ROLE_CUSTOMER, "CUST-1024"),
    ("customer2", "Cust2-Pass!", ROLE_CUSTOMER, "CUST-2048"),
    ("analyst1", "Analyst1-Pass!", ROLE_ANALYST, None),
    ("admin1", "Admin1-Pass!", ROLE_ADMIN, None),
]


def init_db() -> None:
    Base.metadata.create_all(get_engine())
    session = get_session_factory()()
    try:
        if session.query(UserRow).count() == 0:
            for username, password, role, customer_id in SEED_USERS:
                session.add(
                    UserRow(
                        username=username,
                        hashed_password=hash_password(password),
                        role=role,
                        customer_id=customer_id,
                    )
                )
            session.commit()
    finally:
        session.close()


def next_case_id(session: Session) -> str:
    existing = session.query(CaseRow.case_id).all()
    highest = 2000
    for (case_id,) in existing:
        try:
            highest = max(highest, int(case_id.rsplit("-", 1)[1]))
        except (ValueError, IndexError):
            continue
    return f"BFS-FRD-{highest + 1:04d}"


def case_to_json(record: dict[str, Any]) -> str:
    return json.dumps(record, default=str)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
