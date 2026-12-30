from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.api_key import SessionApiKey
from app.models.session import utcnow


class ApiKeyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_session(self, session_id: str) -> SessionApiKey | None:
        stmt = select(SessionApiKey).where(SessionApiKey.session_id == session_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def upsert(
        self,
        session_id: str,
        encrypted_key: str,
        encryption_metadata: dict[str, Any],
        key_hint: str,
    ) -> SessionApiKey:
        existing = self.get_by_session(session_id)
        now = utcnow()
        if existing:
            existing.encrypted_key = encrypted_key
            existing.encryption_metadata = encryption_metadata
            existing.key_hint = key_hint
            existing.updated_at = now
            self.db.commit()
            self.db.refresh(existing)
            return existing

        record = SessionApiKey(
            session_id=session_id,
            encrypted_key=encrypted_key,
            encryption_metadata=encryption_metadata,
            key_hint=key_hint,
            created_at=now,
            updated_at=now,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def delete_by_session(self, session_id: str) -> bool:
        stmt = delete(SessionApiKey).where(SessionApiKey.session_id == session_id)
        result = self.db.execute(stmt)
        self.db.commit()
        return bool(result.rowcount and result.rowcount > 0)
