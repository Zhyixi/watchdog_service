"""Pydantic schemas for watchdog management API."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str
    plant: Literal["TPE", "KS", "VN", "CD"] = "TPE"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class AuthStatusResponse(BaseModel):
    enabled: bool
    ldap_available: bool
    jwt_available: bool
    mode: str
    message: str


class MonitorBase(BaseModel):
    name: str
    code: str
    check_type: Literal["http_get", "http_post_json"] = "http_get"
    url: str
    method: str = "GET"
    headers: dict[str, Any] | None = None
    body: dict[str, Any] | None = None
    timeout_sec: int = Field(default=5, ge=1, le=120)
    expected_status: int = Field(default=200, ge=100, le=599)
    is_enabled: bool = True
    notify_on_failure: bool = True
    notify_cooldown_min: int = Field(default=30, ge=0, le=1440)
    schedule_cron: str | None = None
    environment: str = "prod"
    description: str | None = None


class MonitorCreate(MonitorBase):
    pass


class MonitorUpdate(BaseModel):
    name: str | None = None
    check_type: Literal["http_get", "http_post_json"] | None = None
    url: str | None = None
    method: str | None = None
    headers: dict[str, Any] | None = None
    body: dict[str, Any] | None = None
    timeout_sec: int | None = Field(default=None, ge=1, le=120)
    expected_status: int | None = Field(default=None, ge=100, le=599)
    is_enabled: bool | None = None
    notify_on_failure: bool | None = None
    notify_cooldown_min: int | None = Field(default=None, ge=0, le=1440)
    schedule_cron: str | None = None
    environment: str | None = None
    description: str | None = None


class MonitorResponse(MonitorBase):
    id: int
    last_status: bool | None = None
    last_checked_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MonitorToggleRequest(BaseModel):
    is_enabled: bool


class CheckLogResponse(BaseModel):
    id: int
    monitor_id: int
    checked_at: datetime
    is_ok: bool
    response_time_ms: int | None = None
    error_message: str | None = None
    status_code: int | None = None

    model_config = {"from_attributes": True}


class NotificationConfigBase(BaseModel):
    monitor_id: int | None = None
    to_emails: list[str] = Field(default_factory=list)
    cc_emails: list[str] = Field(default_factory=list)
    bcc_emails: list[str] = Field(default_factory=list)
    sender_email: str | None = None
    sender_password_env_key: str = "WATCHDOG_SENDER_PASSWORD"
    slack_webhook_url: str | None = None


class NotificationConfigUpdate(NotificationConfigBase):
    pass


class NotificationConfigResponse(NotificationConfigBase):
    id: int

    model_config = {"from_attributes": True}


class GlobalSettingsResponse(BaseModel):
    default_schedule_cron: str
    global_enabled: bool


class GlobalSettingsUpdate(BaseModel):
    default_schedule_cron: str | None = None
    global_enabled: bool | None = None


class DashboardMonitorSummary(BaseModel):
    id: int
    name: str
    code: str
    is_enabled: bool
    last_status: bool | None
    last_checked_at: datetime | None
    uptime_24h: float | None = None


class DashboardResponse(BaseModel):
    global_enabled: bool
    default_schedule_cron: str
    monitors: list[DashboardMonitorSummary]
    total_monitors: int
    enabled_monitors: int
    healthy_monitors: int
    unhealthy_monitors: int
