from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import CHAR, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


class UserSession(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        Index("ix_sessions_expires_at", "expires_at"),
    )

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=new_uuid)
    session_id_hash: Mapped[str] = mapped_column(CHAR(64), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    projects: Mapped[list["Project"]] = relationship(  # noqa: F821
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    api_key: Mapped["SessionApiKey | None"] = relationship(  # noqa: F821
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    consent_records: Mapped[list["ConsentRecord"]] = relationship(  # noqa: F821
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
