import ssl

from sqlalchemy.pool import NullPool

from app.core.config import Settings, get_settings
from app.core.database import _build_engine, build_connect_args, should_use_ssl


def test_build_engine_uses_null_pool_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql+pymysql://user:pass@127.0.0.1:3306/briefready_test?charset=utf8mb4",
    )
    get_settings.cache_clear()
    try:
        engine = _build_engine()
        assert isinstance(engine.pool, NullPool)
        engine.dispose()
    finally:
        get_settings.cache_clear()


def test_tidb_cloud_auto_enables_tls():
    settings = Settings(
        _env_file=None,
        database_url=(
            "mysql+pymysql://prefix.root:pass@"
            "gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/BriefReady?charset=utf8mb4"
        ),
    )
    assert should_use_ssl(settings) is True
    args = build_connect_args(settings)
    assert isinstance(args["ssl"], ssl.SSLContext)


def test_local_mysql_disables_tls_by_default():
    settings = Settings(
        _env_file=None,
        database_url="mysql+pymysql://briefready:pass@127.0.0.1:3307/briefready?charset=utf8mb4",
    )
    assert should_use_ssl(settings) is False
    assert build_connect_args(settings) == {}


def test_explicit_database_ssl_override():
    forced_on = Settings(
        _env_file=None,
        database_url="mysql+pymysql://user:pass@db.example.com:3306/app?charset=utf8mb4",
        database_ssl=True,
    )
    assert should_use_ssl(forced_on) is True

    forced_off = Settings(
        _env_file=None,
        database_url="mysql+pymysql://user:pass@gateway01.tidbcloud.com:4000/app?charset=utf8mb4",
        database_ssl=False,
    )
    assert should_use_ssl(forced_off) is False
