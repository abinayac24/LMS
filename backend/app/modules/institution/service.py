"""Institution entity helpers (one ``institutions`` row per tenant)."""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.modules.institution.models import Institution, Qualification
from app.modules.tenants.models import Tenant

_TYPES = ("university", "college", "institute", "school", "other")


async def ensure_institution(session: AsyncSession, tenant_id: uuid.UUID) -> Institution:
    """Return the tenant's institution, creating it from the tenant row if it is missing.

    Needs a tenant-bound session (RLS). Idempotent, so provisioning, the startup role sync and
    the profile endpoint can all call it safely.
    """
    existing = await session.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
    if existing is not None:
        return existing
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    institution = Institution(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        institution_code=re.sub(r"[^A-Za-z0-9]+", "-", tenant.slug).upper()[:50] or "INST",
        display_name=tenant.name,
        institution_type=tenant.type if tenant.type in _TYPES else "other",
        timezone=tenant.timezone,
        accreditations=[],
    )
    session.add(institution)
    await session.flush()
    return institution


async def current_institution_id(session: AsyncSession, tenant_id: uuid.UUID) -> uuid.UUID:
    return (await ensure_institution(session, tenant_id)).id


# ------------------------------------------------------------- qualifications
# (code, name, level). Seeded for every institution; administrators add their own on top.
DEFAULT_QUALIFICATIONS: tuple[tuple[str, str, str], ...] = (
    ("CERT", "Certificate", "certificate"),
    ("DIP", "Diploma", "diploma"),
    ("BACHELOR", "Bachelor's degree", "undergraduate"),
    ("BTECH", "B.Tech", "undergraduate"),
    ("BE", "B.E.", "undergraduate"),
    ("BSC", "B.Sc", "undergraduate"),
    ("BA", "B.A.", "undergraduate"),
    ("BCOM", "B.Com", "undergraduate"),
    ("BBA", "BBA", "undergraduate"),
    ("BCA", "BCA", "undergraduate"),
    ("MASTER", "Master's degree", "postgraduate"),
    ("MTECH", "M.Tech", "postgraduate"),
    ("ME", "M.E.", "postgraduate"),
    ("MSC", "M.Sc", "postgraduate"),
    ("MA", "M.A.", "postgraduate"),
    ("MCOM", "M.Com", "postgraduate"),
    ("MBA", "MBA", "postgraduate"),
    ("MCA", "MCA", "postgraduate"),
    ("PHD", "Ph.D.", "doctorate"),
)
# Generic qualification used when a program is created with only a degree level.
LEVEL_FALLBACK = {
    "certificate": "CERT",
    "diploma": "DIP",
    "undergraduate": "BACHELOR",
    "postgraduate": "MASTER",
    "doctorate": "PHD",
}


async def ensure_default_qualifications(session: AsyncSession, tenant_id: uuid.UUID) -> None:
    """DEVELOPMENT DEMO SEED AND TEST FIXTURES ONLY. Never called for customers: institutions
    start with no qualifications (see migration 0009 and ``provision_system_roles``)."""
    from sqlalchemy.dialects.postgresql import insert as pg_insert

    for code, name, level in DEFAULT_QUALIFICATIONS:
        await session.execute(
            pg_insert(Qualification)
            .values(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                code=code,
                name=name,
                level=level,
                is_default=False,  # never a special 'default' record
            )
            .on_conflict_do_nothing()
        )
