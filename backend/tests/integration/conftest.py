"""Integration fixtures: real PostgreSQL (database ``lms_test``) and real Redis (db 15).

Run with the compose network, e.g.::

    docker compose run --rm --no-deps -e RUN_DB_TESTS=1 \
      -e DATABASE_URL=postgresql+asyncpg://lms_app:lms_app_dev_password@postgres:5432/lms_test \
      -e MIGRATION_DATABASE_URL=postgresql+asyncpg://lms_owner:lms_owner_dev_password@postgres:5432/lms_test \
      -e REDIS_URL=redis://redis:6379/15 backend pytest tests/integration

The schema is dropped and rebuilt through the real Alembic migration + seed scripts once
per session. A guard refuses to touch any database not named ``lms_test``.
"""

import asyncio
import os
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import pytest
from app.core.config import Settings
from app.db.tenant_context import bind_tenant
from app.main import create_app
from app.modules.institution.service import ensure_default_qualifications
from app.modules.tenants.provisioning import (
    create_member,
    create_tenant,
    provision_system_roles,
)
from app.queue.redis import create_redis
from asyncpg import connect
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

RUN_DB_TESTS = os.environ.get("RUN_DB_TESTS") == "1"
DEMO_PASSWORD = "Test@12345"  # noqa: S105


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if RUN_DB_TESTS:
        return
    skip = pytest.mark.skip(reason="integration tests need RUN_DB_TESTS=1 and PostgreSQL/Redis")
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(skip)


def _raw_dsn(url: str) -> str:
    return make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)


async def _reset_schema(owner_url: str) -> None:
    if make_url(owner_url).database != "lms_test":
        raise RuntimeError("Refusing to reset any database other than 'lms_test'")
    conn = await connect(_raw_dsn(owner_url))
    try:
        await conn.execute("DROP SCHEMA public CASCADE")
        await conn.execute("CREATE SCHEMA public")
        await conn.execute("GRANT USAGE ON SCHEMA public TO lms_app")
    finally:
        await conn.close()


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    if not RUN_DB_TESTS:
        return
    owner_url = os.environ["MIGRATION_DATABASE_URL"]
    asyncio.run(_reset_schema(owner_url))
    for cmd in (
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        [sys.executable, "-m", "app.scripts.seed_reference"],
    ):
        subprocess.run(cmd, check=True, env=os.environ.copy())  # noqa: S603


def make_settings(**overrides: object) -> Settings:
    base: dict[str, object] = {
        "env": "test",
        "dev_tenant_header_enabled": True,
        "rate_limit_auth_per_min": 100000,
        "cors_origins": ["http://localhost:5173"],
        "refresh_reuse_grace_seconds": 10,
        "smtp_host": None,  # never send real mail from tests, whatever the container env says
        "malware_scanner": "clamav",  # tests pick their scanner explicitly; never inherit the container's clamd setting
    }
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


@asynccontextmanager
async def running_app(**overrides: object) -> AsyncIterator[tuple[object, AsyncClient]]:
    """App with real engine/redis wired manually (httpx's ASGI transport skips lifespan)."""
    settings = make_settings(**overrides)
    app = create_app(settings)
    engine = create_async_engine(settings.database_url.get_secret_value())
    redis = create_redis(settings.redis_url)
    await redis.flushdb()
    app.state.engine = engine
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    app.state.redis = redis
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield app, client
    finally:
        await redis.aclose()
        await engine.dispose()


@pytest.fixture
async def app_and_client() -> AsyncIterator[tuple[object, AsyncClient]]:
    async with running_app() as pair:
        yield pair


@pytest.fixture
async def api(app_and_client: tuple[object, AsyncClient]) -> AsyncClient:
    return app_and_client[1]


# ------------------------------------------------------------------ DB engines
@pytest.fixture
async def owner_engine() -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(os.environ["MIGRATION_DATABASE_URL"])
    yield engine
    await engine.dispose()


@pytest.fixture
async def app_engine() -> AsyncIterator[AsyncEngine]:
    """Engine for the *runtime* role lms_app (subject to RLS)."""
    engine = create_async_engine(os.environ["DATABASE_URL"])
    yield engine
    await engine.dispose()


@pytest.fixture
def owner_sessions(owner_engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(owner_engine, expire_on_commit=False)


@pytest.fixture
def app_sessions(app_engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(app_engine, expire_on_commit=False)


# --------------------------------------------------------------------- tenants
@dataclass
class Person:
    user_id: uuid.UUID
    membership_id: uuid.UUID
    email: str


@dataclass
class TenantData:
    id: uuid.UUID
    slug: str
    domain: str
    department_id: uuid.UUID
    people: dict[str, Person] = field(default_factory=dict)

    @property
    def headers(self) -> dict[str, str]:
        return {"X-Tenant-Slug": self.slug}

    def email(self, role: str) -> str:
        return self.people[role].email


MakeTenant = Callable[[], "asyncio.Future[TenantData]"]


@pytest.fixture
def make_tenant(owner_sessions: async_sessionmaker[AsyncSession]) -> Callable[..., object]:
    async def factory(status: str = "active") -> TenantData:
        slug = f"t{uuid.uuid4().hex[:12]}"
        department_id = uuid.uuid4()
        async with owner_sessions() as session:
            tenant_id = await create_tenant(
                session,
                name=f"Tenant {slug}",
                slug=slug,
                domain=f"{slug}.example.test",
                status=status,
            )
            await session.commit()
            await bind_tenant(session, tenant_id)
            await provision_system_roles(session, tenant_id, all_roles=True)  # fixtures only
            # Test fixtures only: customers' institutions start with an empty qualification list.
            await ensure_default_qualifications(session, tenant_id)
            data = TenantData(tenant_id, slug, f"{slug}.example.test", department_id)
            specs = (
                ("admin", "institution_admin", "tenant", None),
                ("faculty", "faculty", "department", department_id),
                ("student", "student", "tenant", None),
            )
            for key, role, scope_type, scope_id in specs:
                email = f"{key}@{slug}.test"
                member = await create_member(
                    session,
                    tenant_id,
                    email=email,
                    full_name=f"{key.title()} {slug}",
                    password=DEMO_PASSWORD,
                    role_key=role,
                    scope_type=scope_type,
                    scope_id=scope_id,
                )
                data.people[key] = Person(member.user_id, member.membership_id, email)
            await session.commit()
        return data

    return factory


async def login(client: AsyncClient, tenant: TenantData, role: str, password: str = DEMO_PASSWORD):  # type: ignore[no-untyped-def]
    return await client.post(
        "/api/v1/auth/login",
        headers=tenant.headers,
        json={"email": tenant.email(role), "password": password},
    )


async def access_token(client: AsyncClient, tenant: TenantData, role: str) -> str:
    response = await login(client, tenant, role)
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["accessToken"])
