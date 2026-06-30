"""JWT token helpers."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, status

from services.auth_config import GUEST_USER, JWT_AVAILABLE, is_auth_enabled

JWT_SECRET = os.getenv("JWT_SECRET", "watchdog-dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "8"))


def create_access_token(user_data: dict[str, Any]) -> str:
    if not JWT_AVAILABLE:
        return "guest-token"
    import jwt

    expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRE_HOURS)
    payload = {
        "sub": user_data.get("employeeId") or user_data.get("username"),
        "user": user_data,
        "exp": expire,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    if not is_auth_enabled():
        return {"sub": GUEST_USER["employeeId"], "user": GUEST_USER}
    if not JWT_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT package not installed",
        )
    import jwt

    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
