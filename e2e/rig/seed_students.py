"""Throwaway rig only: academic hierarchy + student enrolment for the synthetic tenant (via the real API + owner SQL)."""
import asyncio, os, sys, uuid
sys.path.insert(0, "/srv")
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.db.tenant_context import bind_tenant, bind_platform

assert make_url(os.environ["MIGRATION_DATABASE_URL"]).database == "lms_browser"
from tests.integration.conftest import DEMO_PASSWORD
from tests.integration.test_institution_people import Client, build_hierarchy

SLUG = "synthetic-uni"


async def main():
    eng = create_async_engine(os.environ["MIGRATION_DATABASE_URL"])
    S = async_sessionmaker(eng, expire_on_commit=False)
    async with S() as s:
        await bind_platform(s)
        tid = (await s.execute(text("SELECT id FROM tenants WHERE slug=:s"), {"s": SLUG})).scalar_one()
        await bind_tenant(s, tid)
        uid = (await s.execute(text("SELECT id FROM users WHERE email=:e"), {"e": f"student@{SLUG}.test"})).scalar_one()
    async with AsyncClient(base_url="http://lmsbr-backend:8000") as api:
        r = await api.post("/api/v1/auth/login", headers={"X-Tenant-Slug": SLUG},
                           json={"email": f"admin@{SLUG}.test", "password": DEMO_PASSWORD})
        assert r.status_code == 200, r.text
        class T:  # minimal TenantData stand-in
            headers = {"X-Tenant-Slug": SLUG}
        admin = Client(api, T(), r.json()["data"]["accessToken"])
        h = await build_hierarchy(admin)
    async with S() as s:
        await bind_tenant(s, tid)
        sid = uuid.uuid4()
        await s.execute(text("INSERT INTO student_profiles (id, tenant_id, user_id, enrollment_no) VALUES (:i,:t,:u,:e)"),
                        {"i": sid, "t": tid, "u": uid, "e": "SYN0001"})
        await s.execute(text("INSERT INTO student_enrollments (tenant_id, student_id, program_id, academic_year_id, batch_id, section_id, status) VALUES (:t,:s,:p,:y,:b,:sec,'active')"),
                        {"t": tid, "s": sid, "p": uuid.UUID(h["program"]), "y": uuid.UUID(h["year"]), "b": uuid.UUID(h["batch"]), "sec": uuid.UUID(h["a"])})
        await s.commit()
    print("enrolled", h["batch"])
    await eng.dispose()

asyncio.run(main())
