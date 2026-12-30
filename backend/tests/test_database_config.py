from sqlalchemy.pool import NullPool

from app.core.database import _build_engine


def test_build_engine_uses_null_pool_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql+pymysql://user:pass@127.0.0.1:3306/briefready_test?charset=utf8mb4",
    )
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        engine = _build_engine()
        assert isinstance(engine.pool, NullPool)
        engine.dispose()
    finally:
        get_settings.cache_clear()
