"""Authentication availability and guest-mode helpers."""

from __future__ import annotations

import os
from typing import Any


def _package_available(module_name: str) -> bool:
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False


LDAP_AVAILABLE = _package_available("ldap3")
JWT_AVAILABLE = _package_available("jwt")

GUEST_USER: dict[str, Any] = {
    "employeeId": "guest",
    "department": "Development",
    "username": "guest",
    "plant": "TPE",
}


def is_auth_enabled() -> bool:
    """Auth is enabled only when explicitly requested and dependencies exist."""
    env = os.getenv("AUTH_ENABLED", "auto").lower()
    if env in {"0", "false", "no", "off"}:
        return False
    if env in {"1", "true", "yes", "on"}:
        return LDAP_AVAILABLE and JWT_AVAILABLE
    return LDAP_AVAILABLE and JWT_AVAILABLE


def auth_status() -> dict[str, Any]:
    enabled = is_auth_enabled()
    return {
        "enabled": enabled,
        "ldap_available": LDAP_AVAILABLE,
        "jwt_available": JWT_AVAILABLE,
        "mode": "ldap" if enabled else "guest",
        "message": (
            "LDAP 驗證已啟用"
            if enabled
            else "驗證套件未安裝或已停用，目前以訪客模式運作"
        ),
    }
