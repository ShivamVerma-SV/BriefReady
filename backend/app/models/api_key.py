from datetime import datetime
from typing import Any

from sqlalchemy import CHAR, JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.session import new_uuid, utcnow


class SessionApiKey(Base):
    __tablename__ = "session_api_keys"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str] = mapped_column(
        CHAR(36),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    encrypted_key: Mapped[str] = mapped_column(Text, nullable=False)
    encryption_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    key_hint: Mapped[str] = mapped_column(String(16), nullable=False, default="••••")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    session: Mapped["UserSession"] = relationship(back_populates="api_key")  # noqa: F821
