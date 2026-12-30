from collections.abc import Generator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_gemini_service
from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import create_app
from app.schemas.analysis import (
    AnalysisResult,
    ClientQuestion,
    ConfirmedFinding,
    DeliverableItem,
    MissingFinding,
    UnclearFinding,
)
from app.services.gemini_service import GeminiService


def make_valid_analysis(source_quote: str = "e-commerce website") -> AnalysisResult:
    return AnalysisResult(
        project_title="Test Clothing Store",
        project_overview="Overview of the requested clothing e-commerce platform.",
        confirmed=[
            ConfirmedFinding(
                requirement="E-commerce website",
                source_quote=source_quote,
                explanation="Explicitly stated in request.",
            )
        ],
        unclear=[
            UnclearFinding(
                requirement="Visual style",
                source_quote="modern",
                why_unclear="Subjective adjective.",
                clarification_needed="Share reference designs.",
            )
        ],
        missing=[
            MissingFinding(
                field="Payment gateway",
                reason="Not mentioned.",
                status="To be confirmed",
            )
        ],
        deliverables=[
            DeliverableItem(
                title="Storefront",
                description="Storefront UI.",
                completion_status="pending",
            )
        ],
        client_questions=[
            ClientQuestion(
                question="Which payment methods should be supported?",
                related_requirement="Payment gateway",
                priority="high",
            )
        ],
    )


@pytest.fixture()
def test_settings() -> Settings:
    return Settings(
        app_env="test",
        database_url="sqlite:///:memory:",
        session_secret="test-session-secret-32-bytes-long-abc",
        encryption_master_key="dGVzdC1tYXN0ZXIta2V5LTMyLWJ5dGVzLWxvbmctMTI=",
        gemini_api_key="default-env-fake-key-123456",
        gemini_model="gemini-4-hydrogen",
        disclosure_version="2026-12-v1",
        cookie_secure=False,
        cookie_samesite="lax",
        allowed_origins="http://localhost:5173",
    )


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def mock_gemini() -> MagicMock:
    mock = MagicMock(spec=GeminiService)
    mock.model = "gemini-4-hydrogen"
    mock.analyze_request.return_value = make_valid_analysis()
    mock.validate_api_key.return_value = (True, "API key validated successfully.", None)
    return mock


@pytest.fixture()
def app_factory(db_session: Session, test_settings: Settings, mock_gemini: MagicMock):
    def _build(settings_override: Settings | None = None):
        active_settings = settings_override or test_settings
        app = create_app()

        def _override_db() -> Generator[Session, None, None]:
            yield db_session

        app.dependency_overrides[get_db] = _override_db
        app.dependency_overrides[get_settings] = lambda: active_settings
        app.dependency_overrides[get_gemini_service] = lambda: mock_gemini
        return app

    return _build


@pytest.fixture()
def client(app_factory) -> TestClient:
    return TestClient(app_factory())


def bootstrap_session(client: TestClient) -> str:
    res = client.get("/api/v1/session")
    assert res.status_code == 200
    token = res.json()["csrf_token"]
    assert token
    return token


def accept_consent(client: TestClient, csrf: str) -> None:
    res = client.post(
        "/api/v1/consent/acknowledge",
        json={"acknowledged": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert res.status_code == 200
    assert res.json()["acknowledged"] is True
