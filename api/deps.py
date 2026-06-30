"""FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated, Any, Generator

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from repositories.monitor_repository import MonitorRepository, SettingsRepository
from services.auth_config import GUEST_USER, is_auth_enabled
from services.jwt_service import decode_access_token

security = HTTPBearer(auto_error=False)


def get_db_session(request: Request) -> Generator:
    db = request.app.container.sql_db()
    with db.session() as session:
        yield session


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> dict[str, Any]:
    if not is_auth_enabled():
        return GUEST_USER

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    user = payload.get("user")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    return user


def get_monitor_repo(session=Depends(get_db_session)) -> MonitorRepository:
    return MonitorRepository(session)


def get_settings_repo(session=Depends(get_db_session)) -> SettingsRepository:
    return SettingsRepository(session)
