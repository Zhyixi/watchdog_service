"""Authentication API routes."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status

from api.deps import get_current_user
from schemas.watchdog_schemas import AuthStatusResponse, LoginRequest, TokenResponse
from services.auth_config import GUEST_USER, auth_status, is_auth_enabled
from services.jwt_service import create_access_token
from services.ldap_auth import LDAPAuthenticationError, LDAPNotAvailableError, authenticate_ldap

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/status", response_model=AuthStatusResponse)
async def get_auth_status():
    return auth_status()


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest):
    if not is_auth_enabled():
        token = create_access_token(GUEST_USER)
        return TokenResponse(access_token=token, user=GUEST_USER)

    try:
        user = authenticate_ldap(payload.username, payload.password, payload.plant)
    except LDAPNotAvailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except LDAPAuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=user)


@router.get("/me")
async def me(current_user: Annotated[dict[str, Any], Depends(get_current_user)]):
    return {"user": current_user}
