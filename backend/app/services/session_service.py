from dataclasses import dataclass

from fastapi import Request, Response
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import (
    generate_csrf_token,
    generate_session_token,
    hash_session_token,
)
from app.models.session import UserSession
from app.repositories.session_repo import SessionRepository


@dataclass
class ResolvedSession:
    user_session: UserSession
    raw_session_token: str | None
    csrf_token: str
    is_new: bool


class SessionService:
    """Manages anonymous, HttpOnly cookie-isolated sessions and CSRF tokens."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.repo = SessionRepository(db)
        self.settings = settings

    def resolve_or_create(self, request: Request, response: Response) -> ResolvedSession:
        raw_token = request.cookies.get(self.settings.session_cookie_name)
        csrf_cookie = request.cookies.get(self.settings.csrf_cookie_name)

        user_session: UserSession | None = None
        if raw_token:
            token_hash = hash_session_token(raw_token, self.settings.session_secret)
            candidate = self.repo.get_by_hash(token_hash)
            if candidate and not self.repo.is_expired(candidate):
                user_session = self.repo.touch(candidate, self.settings.session_ttl_days)

        is_new = False
        if user_session is None:
            raw_token = generate_session_token()
            token_hash = hash_session_token(raw_token, self.settings.session_secret)
            user_session = self.repo.create(token_hash, self.settings.session_ttl_days)
            is_new = True

        csrf_token = csrf_cookie or generate_csrf_token()
        self._set_session_cookies(response, raw_token if is_new else None, csrf_token)
        return ResolvedSession(
            user_session=user_session,
            raw_session_token=raw_token if is_new else None,
            csrf_token=csrf_token,
            is_new=is_new,
        )

    def get_existing(self, request: Request) -> UserSession | None:
        raw_token = request.cookies.get(self.settings.session_cookie_name)
        if not raw_token:
            return None
        token_hash = hash_session_token(raw_token, self.settings.session_secret)
        candidate = self.repo.get_by_hash(token_hash)
        if not candidate or self.repo.is_expired(candidate):
            return None
        return self.repo.touch(candidate, self.settings.session_ttl_days)

    def _set_session_cookies(
        self,
        response: Response,
        new_session_token: str | None,
        csrf_token: str,
    ) -> None:
        max_age = self.settings.session_ttl_days * 24 * 60 * 60
        secure = self.settings.effective_cookie_secure
        samesite = self.settings.cookie_samesite

        if new_session_token is not None:
            response.set_cookie(
                key=self.settings.session_cookie_name,
                value=new_session_token,
                max_age=max_age,
                httponly=True,
                secure=secure,
                samesite=samesite,
                path="/",
            )

        # Double-submit CSRF cookie: readable by frontend JS on same origin so it can mirror in X-CSRF-Token.
        response.set_cookie(
            key=self.settings.csrf_cookie_name,
            value=csrf_token,
            max_age=max_age,
            httponly=False,
            secure=secure,
            samesite=samesite,
            path="/",
        )
