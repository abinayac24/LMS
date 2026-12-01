"""Authenticated request context handed to route handlers and services."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.engine import Authorizer
from app.modules.audit.bulk import BulkAuditCollector
from app.modules.audit.service import RequestMeta
from app.modules.tenants.resolver import TenantInfo


@dataclass
class AuthContext:
    tenant: TenantInfo
    user_id: uuid.UUID
    membership_id: uuid.UUID
    session_id: uuid.UUID
    user_type: str
    email: str
    full_name: str
    db: AsyncSession  # tenant- and user-bound session (RLS active)
    authz: Authorizer
    meta: RequestMeta
    must_change_password: bool = False
    # Set ONLY by build_job_context for bulk jobs; None for every request (per-event audit).
    audit_collector: BulkAuditCollector | None = None

    @property
    def tenant_id(self) -> uuid.UUID:
        return self.tenant.id
