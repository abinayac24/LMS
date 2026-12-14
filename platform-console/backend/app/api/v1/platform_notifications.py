"""Notification Management: email delivery settings under
/api/v1/platform/notification-settings/email (ADR-0041).

Viewing needs `notification.view_settings`; changing, resetting and the test button need
`notification.update_settings`. The SMTP password is write-only: no response ever carries it.
"""

import re
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.authorization.dependencies import require_platform_permission
from app.core.rate_limit import limit_email_test
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin import email_settings as service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/notification-settings/email", tags=["platform-notifications"])

View = Annotated[PlatformActor, Depends(require_platform_permission("notification.view_settings"))]
Update = Annotated[
    PlatformActor, Depends(require_platform_permission("notification.update_settings"))
]

_HOST = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$")
_MAIL_FROM = re.compile(r"^[^@\s]+@[^@\s]+$")
Host = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=253)]
Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
MailFrom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]


class EmailSettingsOut(BaseModel):
    source: Literal["portal", "environment", "none"]
    host: str | None
    port: int | None
    security: Literal["none", "starttls", "ssl"] | None
    username: str | None
    password_set: bool
    mail_from: str | None
    version: int | None
    updated_at: datetime | None
    encryption_available: bool


class SaveEmailSettingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    host: Host
    port: Annotated[int, Field(ge=1, le=65535)]
    security: Literal["none", "starttls", "ssl"]
    # No username means no login (the password is removed with it).
    username: Username | None = None
    # Omitted or null keeps the stored password. Never returned by any endpoint.
    password: Annotated[str | None, Field(min_length=1, max_length=1024, repr=False)] = None
    mail_from: MailFrom
    # None only for the very first save; afterwards the version the page was loaded with.
    version: Annotated[int, Field(ge=1)] | None = None

    @field_validator("host")
    @classmethod
    def _host_shape(cls, value: str) -> str:
        if not _HOST.match(value):
            raise ValueError("Enter a host name such as smtp.example.com")
        return value

    @field_validator("mail_from")
    @classmethod
    def _address_shape(cls, value: str) -> str:
        if not _MAIL_FROM.match(value):
            raise ValueError("Enter a valid email address")
        return value


class TestResultOut(BaseModel):
    # Where the settings came from ("portal" or "environment"); the message goes to YOUR address.
    source: Literal["portal", "environment"]


def _current(request: Request, actor: PlatformActor, message: str) -> Any:
    return SuccessEnvelope[EmailSettingsOut].model_validate(
        success_body(request, EmailSettingsOut.model_validate(service.describe(actor)), message)
    )


@router.get("", summary="The email delivery settings in use (never the password)")
def get_settings_view(request: Request, actor: View) -> Any:
    return _current(request, actor, "OK")


@router.put("", summary="Save the email delivery settings")
def save_settings(request: Request, body: SaveEmailSettingsRequest, actor: Update) -> Any:
    service.save(
        actor,
        host=body.host,
        port=body.port,
        security=body.security,
        username=body.username,
        password=body.password,
        mail_from=body.mail_from,
        version=body.version,
        request_id=get_request_id(request),
    )
    return _current(request, actor, "Email settings saved")


@router.delete("", summary="Forget the saved settings and go back to the server's configuration")
def reset_settings(request: Request, actor: Update) -> Any:
    service.reset(actor, request_id=get_request_id(request))
    return _current(request, actor, "Email settings reset")


@router.post("/test", summary="Send a test email to your own address")
def send_test_email(request: Request, actor: Update) -> Any:
    limit_email_test(actor.user_id)
    source = service.send_test(actor, request_id=get_request_id(request))
    return SuccessEnvelope[TestResultOut].model_validate(
        success_body(request, TestResultOut.model_validate({"source": source}), "Test email sent")
    )
