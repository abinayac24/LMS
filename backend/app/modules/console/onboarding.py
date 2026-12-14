"""Invitation acceptance on the INSTITUTION app (port 5173): ``POST /api/v1/auth/accept-invitation``.

The Super Admin console creates an organization and its first administrator through the console
link and e-mails the single-use token; the administrator opens the link on the institution app and
chooses a password here. The tenant comes from the host (never the body) and the session is
tenant-bound, so a token issued by another institution simply does not exist here.
"""

import hashlib
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, get_request_meta, get_tenant
from app.authz.dependencies import public_endpoint
from app.core.errors import BusinessRuleError
from app.modules.audit.service import RequestMeta, record_audit
from app.modules.auth.passwords import check_password_strength, hash_password
from app.modules.console.models import UserInvitation
from app.modules.identity.models import User, UserCredential
from app.modules.tenants.resolver import TenantInfo

onboarding_router = APIRouter(prefix="/auth", tags=["auth"])


def hash_invitation_token(token: str) -> str:
    """Invitation tokens are 256-bit random values, so a plain SHA-256 is sufficient."""
    return hashlib.sha256(token.encode()).hexdigest()


class AcceptInvitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: Annotated[str, StringConstraints(min_length=20, max_length=200)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


@onboarding_router.post(
    "/accept-invitation",
    status_code=204,
    dependencies=[Depends(public_endpoint)],
    summary="Activate an invited account and choose a password",
)
async def accept_invitation(
    body: AcceptInvitation,
    tenant: TenantInfo = Depends(get_tenant),
    db: AsyncSession = Depends(get_db_session),
    meta: RequestMeta = Depends(get_request_meta),
) -> None:
    """The link is single use and expires."""
    now = datetime.now(UTC)
    invalid = BusinessRuleError(
        "This invitation link is not valid. Open the link from your latest invitation email, "
        "or ask your administrator for a new one.",
        code="INVITATION_INVALID",
    )
    invitation = await db.scalar(
        select(UserInvitation)
        .where(UserInvitation.token_hash == hash_invitation_token(body.token))
        .with_for_update()
    )
    if invitation is None:
        raise invalid
    # The token is a 256-bit secret, so telling its holder WHY it no longer works leaks nothing.
    if invitation.accepted_at is not None:
        raise BusinessRuleError(
            "This invitation has already been used. Sign in with your email and the password "
            "you chose.",
            code="INVITATION_USED",
        )
    if invitation.expires_at <= now:
        raise BusinessRuleError(
            "This invitation link has expired. Ask your administrator to send a new one.",
            code="INVITATION_EXPIRED",
        )
    user = await db.get(User, invitation.user_id)
    if user is None or user.status != "active":
        raise invalid
    check_password_strength(body.password)
    new_hash = await hash_password(body.password)
    await db.execute(
        update(UserCredential)
        .where(UserCredential.user_id == user.id)
        .values(
            password_hash=new_hash,
            must_change_password=False,
            failed_attempts=0,
            locked_until=None,
            password_changed_at=now,
        )
    )
    invitation.accepted_at = now
    await record_audit(
        db,
        tenant_id=tenant.id,
        action="auth.invitation_accepted",
        meta=meta,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
    )
    await db.commit()
