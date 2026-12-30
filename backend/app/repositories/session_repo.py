from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.session import UserSession, utcnow


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_hash(self, session_id_hash: str) -> UserSession | None:
        stmt = select(UserSession).where(UserSession.session_id_hash == session_id_hash)
        return self.db.execute(stmt).scalar_one_or_none()

    def create(self, session_id_hash: str, ttl_days: int) -> UserSession:
        now = utcnow()
        user_session = UserSession(
            session_id_hash=session_id_hash,
            created_at=now,
            last_activity_at=now,
            expires_at=now + timedelta(days=ttl_days),
        )
        self.db.add(user_session)
        self.db.commit()
        self.db.refresh(user_session)
        return user_session

    def is_expired(self, user_session: UserSession) -> bool:
        return _ensure_utc(user_session.expires_at) <= utcnow()

    def touch(self, user_session: UserSession, ttl_days: int) -> UserSession:
        now = utcnow()
        user_session.last_activity_at = now
        # Sliding expiry keeps active sessions alive within retention policy.
        new_expiry = now + timedelta(days=ttl_days)
        if _ensure_utc(user_session.expires_at) < new_expiry:
            user_session.expires_at = new_expiry
        self.db.commit()
        self.db.refresh(user_session)
        return user_session
