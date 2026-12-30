import os
import secrets

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.models.session import UserSession
from app.repositories.api_key_repo import ApiKeyRepository
from app.repositories.consent_repo import ConsentRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.session_repo import SessionRepository


@pytest.mark.skipif(
    os.getenv("RUN_MYSQL_INTEGRATION") != "1",
    reason="Set RUN_MYSQL_INTEGRATION=1 to run against live MySQL 8.4.",
)
def test_mysql_persistence_and_cascade_delete():
    engine = create_engine(get_settings().database_url, future=True)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    session_id: str | None = None
    try:
        sess_repo = SessionRepository(db)
        proj_repo = ProjectRepository(db)
        key_repo = ApiKeyRepository(db)
        consent_repo = ConsentRepository(db)

        unique_hash = secrets.token_hex(32)
        user_session = sess_repo.create(unique_hash, ttl_days=1)
        sid = user_session.id
        session_id = sid

        proj = proj_repo.create(
            session_id=sid,
            title="MySQL Smoke Test",
            description="Testing MySQL persistence.",
            original_request="Build a test app.",
            analysis_json={"project_title": "Test", "project_overview": "Desc"},
        )
        key_repo.upsert(sid, "cipher", {"alg": "AES-256-GCM", "v": 1, "nonce": "abc"}, "••••1234")
        consent_repo.record(sid, "2026-12-v1")

        proj_id = proj.id
        assert proj_repo.get_by_id_and_session(proj_id, sid) is not None
        assert key_repo.get_by_session(sid) is not None
        assert consent_repo.get_for_version(sid, "2026-12-v1") is not None

        # Deleting the session cascades cleanly to all child records.
        db.delete(user_session)
        db.commit()
        session_id = None

        assert (
            db.execute(
                text("SELECT COUNT(*) FROM projects WHERE id = :id"),
                {"id": proj_id},
            ).scalar()
            == 0
        )
        assert (
            db.execute(
                text("SELECT COUNT(*) FROM session_api_keys WHERE session_id = :sid"),
                {"sid": sid},
            ).scalar()
            == 0
        )
        assert (
            db.execute(
                text("SELECT COUNT(*) FROM consent_records WHERE session_id = :sid"),
                {"sid": sid},
            ).scalar()
            == 0
        )
    finally:
        if session_id is not None:
            leftover = db.get(UserSession, session_id)
            if leftover is not None:
                db.delete(leftover)
                db.commit()
        db.close()
        engine.dispose()
