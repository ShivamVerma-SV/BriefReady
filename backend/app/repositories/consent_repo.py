from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.consent import ConsentRecord
from app.models.session import utcnow


class ConsentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_version(self, session_id: str, disclosure_version: str) -> ConsentRecord | None:
        stmt = select(ConsentRecord).where(
            ConsentRecord.session_id == session_id,
            ConsentRecord.disclosure_version == disclosure_version,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def record(self, session_id: str, disclosure_version: str) -> ConsentRecord:
        existing = self.get_for_version(session_id, disclosure_version)
        if existing:
            return existing
        record = ConsentRecord(
            session_id=session_id,
            disclosure_version=disclosure_version,
            acknowledged_at=utcnow(),
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record
