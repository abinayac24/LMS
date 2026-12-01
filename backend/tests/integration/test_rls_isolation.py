"""Database-level tenant isolation: runs as the *runtime* role lms_app, no application code."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.authz.system_roles import SYSTEM_ROLES
from app.db.tenant_context import bind_tenant
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData

pytestmark = pytest.mark.integration

TENANT_TABLES = ["tenant_memberships", "roles", "role_permissions", "user_roles", "sessions"]


async def _count(session: AsyncSession, sql: str, **params: Any) -> int:
    return int((await session.execute(text(sql), params)).scalar_one())


async def test_runtime_role_cannot_bypass_rls(
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    async with app_sessions() as s:
        row = (
            await s.execute(
                text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
            )
        ).one()
        assert (row.rolsuper, row.rolbypassrls) == (False, False)
        # And it owns none of the tables (owners could otherwise ALTER ... DISABLE RLS).
        owned = await _count(
            s,
            "SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tableowner=current_user",
        )
        assert owned == 0


async def test_rls_enabled_and_forced_on_every_tenant_table(
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    async with owner_sessions() as s:
        rows = (
            await s.execute(
                text(
                    "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class "
                    "WHERE relname = ANY(:names)"
                ),
                {
                    "names": [
                        *TENANT_TABLES,
                        "audit_events",
                        "users",
                        "user_credentials",
                    ]
                },
            )
        ).all()
    assert len(rows) == len(TENANT_TABLES) + 3
    assert all(r.relrowsecurity and r.relforcerowsecurity for r in rows), rows


async def test_unbound_session_sees_nothing(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    await make_tenant()
    async with app_sessions() as s:  # no tenant context at all
        for table in [*TENANT_TABLES, "audit_events", "users", "user_credentials"]:
            assert await _count(s, f"SELECT count(*) FROM {table}") == 0, table


async def test_bound_session_sees_only_its_tenant(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        assert await _count(s, "SELECT count(*) FROM roles") == len(SYSTEM_ROLES)
        assert await _count(s, "SELECT count(*) FROM roles WHERE tenant_id = :t", t=b.id) == 0
        assert await _count(s, "SELECT count(*) FROM tenant_memberships") == 3
        assert await _count(s, "SELECT count(*) FROM user_roles") == 3
        assert await _count(s, "SELECT count(*) FROM users") == 3
        assert (
            await _count(s, "SELECT count(*) FROM users WHERE id = :u", u=b.people["admin"].user_id)
            == 0
        )
        assert await _count(s, "SELECT count(*) FROM user_credentials") == 3


async def test_binding_survives_commit(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        assert await _count(s, "SELECT count(*) FROM roles") == len(SYSTEM_ROLES)
        await s.commit()  # new transaction: the after_begin hook must re-apply the GUCs
        assert await _count(s, "SELECT count(*) FROM roles") == len(SYSTEM_ROLES)


async def test_cannot_write_rows_for_another_tenant(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        with pytest.raises(DBAPIError, match="row-level security"):
            await s.execute(
                text("INSERT INTO roles (tenant_id, key, name) VALUES (:t, 'evil', 'Evil')"),
                {"t": b.id},
            )


async def test_cannot_update_or_delete_other_tenants_rows(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        res = await s.execute(
            text("UPDATE roles SET name = 'pwned' WHERE tenant_id = :t"), {"t": b.id}
        )
        assert res.rowcount == 0
        res = await s.execute(text("DELETE FROM roles WHERE tenant_id = :t"), {"t": b.id})
        assert res.rowcount == 0
        res = await s.execute(
            text("UPDATE users SET full_name = 'pwned' WHERE id = :u"),
            {"u": b.people["admin"].user_id},
        )
        assert res.rowcount == 0


async def test_unbound_session_cannot_insert_users(
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    async with app_sessions() as s:
        with pytest.raises(DBAPIError, match="row-level security"):
            await s.execute(text("INSERT INTO users (email, full_name) VALUES ('x@y.z', 'X')"))


async def test_composite_fk_blocks_cross_tenant_references(
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with owner_sessions() as o:
        await bind_tenant(o, b.id)
        role_b = (await o.execute(text("SELECT id FROM roles WHERE key = 'student'"))).scalar_one()

    # tenant A's row (passes RLS WITH CHECK) pointing at tenant B's role -> FK violation
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        with pytest.raises(IntegrityError, match="fk_user_roles_role"):
            await s.execute(
                text(
                    "INSERT INTO user_roles (tenant_id, user_id, role_id, scope_type) "
                    "VALUES (:t, :u, :r, 'tenant')"
                ),
                {"t": a.id, "u": a.people["student"].user_id, "r": role_b},
            )

    # tenant A role assigned to a person who is only a member of tenant B -> FK violation
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        role_a = (await s.execute(text("SELECT id FROM roles WHERE key = 'student'"))).scalar_one()
        with pytest.raises(IntegrityError, match="fk_user_roles_membership"):
            await s.execute(
                text(
                    "INSERT INTO user_roles (tenant_id, user_id, role_id, scope_type) "
                    "VALUES (:t, :u, :r, 'tenant')"
                ),
                {"t": a.id, "u": b.people["student"].user_id, "r": role_a},
            )


async def test_scope_consistency_check_constraint(
    make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    async with owner_sessions() as o:
        await bind_tenant(o, a.id)
        role = (await o.execute(text("SELECT id FROM roles WHERE key = 'faculty'"))).scalar_one()
        with pytest.raises(IntegrityError, match="scope_consistency"):
            await o.execute(
                text(
                    "INSERT INTO user_roles (tenant_id, user_id, role_id, scope_type, scope_id) "
                    "VALUES (:t, :u, :r, 'department', NULL)"
                ),
                {"t": a.id, "u": a.people["faculty"].user_id, "r": role},
            )


async def test_tenant_scoped_uniqueness(
    make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with owner_sessions() as o:
        await bind_tenant(o, a.id)
        with pytest.raises(IntegrityError, match="uq_roles_tenant_key"):
            await o.execute(
                text("INSERT INTO roles (tenant_id, key, name) VALUES (:t, 'faculty', 'dup')"),
                {"t": a.id},
            )
        await o.rollback()
        # ...but the same key is fine in another tenant (uniqueness is tenant-scoped).
        await bind_tenant(o, b.id)
        await o.execute(
            text("INSERT INTO roles (tenant_id, key, name) VALUES (:t, 'custom_x', 'Custom')"),
            {"t": b.id},
        )
        await o.execute(
            text("INSERT INTO roles (tenant_id, key, name) VALUES (:t, 'custom_x2', 'Custom')"),
            {"t": b.id},
        )


async def test_audit_events_are_append_only(
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a: TenantData = await make_tenant()
    event_id = uuid.uuid4()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        await s.execute(
            text("INSERT INTO audit_events (id, tenant_id, action) VALUES (:i, :t, 'test.event')"),
            {"i": event_id, "t": a.id},
        )
        await s.commit()
        assert await _count(s, "SELECT count(*) FROM audit_events WHERE id = :i", i=event_id) == 1

        with pytest.raises(DBAPIError, match="permission denied"):
            await s.execute(
                text("UPDATE audit_events SET action = 'x' WHERE id = :i"), {"i": event_id}
            )
        await s.rollback()
        with pytest.raises(DBAPIError, match="permission denied"):
            await s.execute(text("DELETE FROM audit_events WHERE id = :i"), {"i": event_id})
        await s.rollback()

    # FORCE RLS applies to the schema owner too: with no UPDATE/DELETE policy no row is even
    # eligible, so the statements are silent no-ops and the event survives.
    async with owner_sessions() as o:
        await bind_tenant(o, a.id)
        res = await o.execute(
            text("UPDATE audit_events SET action = 'x' WHERE id = :i"), {"i": event_id}
        )
        assert res.rowcount == 0
        res = await o.execute(text("DELETE FROM audit_events WHERE id = :i"), {"i": event_id})
        assert res.rowcount == 0
        assert await _count(o, "SELECT count(*) FROM audit_events WHERE id = :i", i=event_id) == 1

        # TRUNCATE is not subject to RLS: the immutability trigger is the last line of defence.
        with pytest.raises(DBAPIError, match="append-only"):
            await o.execute(text("TRUNCATE audit_events"))


async def test_runtime_role_cannot_modify_global_reference_tables(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        for sql in (
            "INSERT INTO tenants (name, slug) VALUES ('x', 'xx')",
            "DELETE FROM tenants",
            "UPDATE tenants SET slug = 'hijack'",
            "UPDATE tenants SET status = 'archived'",
            "INSERT INTO permissions (key, domain) VALUES ('a.b.c', 'a')",
            "DELETE FROM users",
        ):
            with pytest.raises(DBAPIError, match="permission denied"):
                await s.execute(text(sql))
            await s.rollback()
            await bind_tenant(s, a.id)


async def test_runtime_role_can_only_update_its_own_tenant_profile(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        own = await s.execute(
            text("UPDATE tenants SET name = 'Renamed A' WHERE id = :t"), {"t": a.id}
        )
        assert own.rowcount == 1
        other = await s.execute(
            text("UPDATE tenants SET name = 'Pwned' WHERE id = :t"), {"t": b.id}
        )
        assert other.rowcount == 0  # RLS: only the current tenant row is updatable
        await s.rollback()


async def test_hierarchy_integrity_is_enforced_by_composite_foreign_keys(
    make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    """A batch must belong to the enrollment's program and a section to its batch - in SQL."""
    a: TenantData = await make_tenant()
    async with owner_sessions() as o:
        await bind_tenant(o, a.id)
        ids = {}
        for name in ("campus", "dept", "year", "student"):
            ids[name] = uuid.uuid4()
        await o.execute(
            text(
                "INSERT INTO campuses (id, tenant_id, institution_id, code, name, timezone) "
                "SELECT :i, :t, id, 'C1', 'C', 'UTC' FROM institutions"
            ),
            {"i": ids["campus"], "t": a.id},
        )
        await o.execute(
            text(
                "INSERT INTO departments (id, tenant_id, campus_id, code, name) VALUES (:i, :t, :c, 'D1', 'D')"
            ),
            {"i": ids["dept"], "t": a.id, "c": ids["campus"]},
        )
        await o.execute(
            text(
                "INSERT INTO academic_years (id, tenant_id, institution_id, code, label, start_date, end_date) "
                "SELECT :i, :t, id, 'Y', 'Y', '2025-01-01', '2025-12-31' FROM institutions"
            ),
            {"i": ids["year"], "t": a.id},
        )
        programs, batches, sections = [], [], []
        for n in ("P1", "P2"):
            pid, bid, sid = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
            await o.execute(
                text(
                    "INSERT INTO programs (id, tenant_id, department_id, code, name, qualification_id) "
                    "SELECT :i, :t, :d, :c, :c, id FROM qualifications WHERE code = 'BACHELOR'"
                ),
                {"i": pid, "t": a.id, "d": ids["dept"], "c": n},
            )
            await o.execute(
                text(
                    "INSERT INTO batches (id, tenant_id, program_id, campus_id, academic_year_id, "
                    "batch_code, name) VALUES (:i, :t, :p, :c, :y, :bc, 'B')"
                ),
                {
                    "i": bid,
                    "t": a.id,
                    "p": pid,
                    "c": ids["campus"],
                    "y": ids["year"],
                    "bc": f"B-{n}",
                },
            )
            await o.execute(
                text(
                    "INSERT INTO sections (id, tenant_id, batch_id, code, name) "
                    "VALUES (:i, :t, :b, 'S', 'S')"
                ),
                {"i": sid, "t": a.id, "b": bid},
            )
            programs.append(pid), batches.append(bid), sections.append(sid)
        member = a.people["student"].user_id
        await o.execute(
            text(
                "INSERT INTO student_profiles (id, tenant_id, user_id, enrollment_no) VALUES (:i, :t, :u, 'E1')"
            ),
            {"i": ids["student"], "t": a.id, "u": member},
        )

        await o.commit()  # keep the setup rows when a negative case rolls back
        await bind_tenant(o, a.id)

        base = "INSERT INTO student_enrollments (tenant_id, student_id, program_id, academic_year_id, batch_id, section_id, status) VALUES (:t, :s, :p, :y, :b, :sec, 'draft')"
        params = {"t": a.id, "s": ids["student"], "y": ids["year"]}
        # batch of program 2 under program 1 -> rejected
        with pytest.raises(IntegrityError, match="fk_student_enrollments_batch_program"):
            await o.execute(text(base), {**params, "p": programs[0], "b": batches[1], "sec": None})
        await o.rollback()
        await bind_tenant(o, a.id)
        # section of batch 2 under batch 1 -> rejected
        with pytest.raises(IntegrityError, match="fk_student_enrollments_section_batch"):
            await o.execute(
                text(base), {**params, "p": programs[0], "b": batches[0], "sec": sections[1]}
            )
