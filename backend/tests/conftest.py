import os
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient

# Valid test configuration; set before any Settings() is built.
os.environ.setdefault("ENV", "test")
os.environ["SMTP_HOST"] = ""  # tests never send real mail, whatever the container env says
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("JWT_ACCESS_SECRET", "a" * 40)
os.environ.setdefault("JWT_REFRESH_SECRET", "b" * 40)

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


class FakePipeline:
    def __init__(self, store: dict[str, int]) -> None:
        self.store = store
        self.key = ""

    async def __aenter__(self) -> "FakePipeline":
        return self

    async def __aexit__(self, *_: Any) -> None:
        return None

    def incr(self, key: str) -> None:
        self.key = key
        self.store[key] = self.store.get(key, 0) + 1

    def expire(self, *_: Any, **__: Any) -> None:
        return None

    def ttl(self, *_: Any) -> None:
        return None

    async def execute(self) -> list[Any]:
        return [self.store[self.key], True, 42]


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, int] = {}

    def pipeline(self, transaction: bool = True) -> FakePipeline:
        return FakePipeline(self.store)

    async def ping(self) -> bool:
        return True

    async def aclose(self) -> None:
        return None


@pytest.fixture
def settings() -> Settings:
    return Settings(  # type: ignore[call-arg]
        env="test",
        rate_limit_auth_per_min=3,
        cors_origins=["http://localhost:5173"],
    )


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[AsyncClient]:
    app = create_app(settings)
    # Skip lifespan (no real Postgres/Redis in unit tests); inject fakes.
    app.state.redis = FakeRedis()
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
def empty_trust() -> Any:
    """Catalogue unit tests that run without a database: nothing registered, nothing approved."""
    from app.modules.lms.services import dataset_trust

    with dataset_trust.override(dataset_trust.Trust()):
        yield
