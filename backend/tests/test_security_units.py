"""Pure unit tests: tokens, passwords, system-role definitions, route authorization coverage."""

import time
import uuid
from typing import Any

import jwt
import pytest
from app.authz.dependencies import (
    AUTHZ_MARKER,
    public_endpoint,
    require_authenticated,
    require_permission,
)
from app.authz.permissions import PERMISSION_INDEX, P
from app.authz.system_roles import FACULTY, INSTITUTION_ADMIN, STUDENT, SYSTEM_ROLES
from app.core.config import Settings
from app.core.errors import UnauthorizedError
from app.main import create_app
from app.modules.auth.passwords import hash_password, needs_rehash, verify_password
from app.modules.auth.tokens import (
    create_access_token,
    decode_access_token,
    hash_refresh_token,
    new_refresh_token,
)
from fastapi import APIRouter, Depends, FastAPI
from fastapi.dependencies.utils import get_dependant
from fastapi.routing import APIRoute
from pydantic import SecretStr


@pytest.fixture
def cfg() -> Settings:
    return Settings(  # type: ignore[call-arg]
        env="test",
        database_url="postgresql+asyncpg://u:p@h/db",
        redis_url="redis://h/0",
        jwt_access_secret="a" * 40,
        jwt_refresh_secret="b" * 40,
    )


def _ids() -> dict[str, uuid.UUID]:
    return {k: uuid.uuid4() for k in ("user_id", "tenant_id", "membership_id", "session_id")}


def test_access_token_roundtrip(cfg: Settings) -> None:
    ids = _ids()
    token, ttl = create_access_token(cfg, user_type="staff", **ids)
    claims = decode_access_token(cfg, token)
    assert ttl == 900
    assert (claims.user_id, claims.tenant_id, claims.session_id) == (
        ids["user_id"],
        ids["tenant_id"],
        ids["session_id"],
    )


@pytest.mark.parametrize(
    "kind", ["wrong_secret", "expired", "audience", "issuer", "alg_none", "garbage"]
)
def test_bad_access_tokens_rejected(cfg: Settings, kind: str) -> None:
    ids = _ids()
    good, _ = create_access_token(cfg, user_type="staff", **ids)
    claims = jwt.decode(good, options={"verify_signature": False})
    secret = cfg.jwt_access_secret.get_secret_value()
    token = {
        "wrong_secret": jwt.encode(claims, "z" * 40, algorithm="HS256"),
        "expired": jwt.encode({**claims, "exp": int(time.time()) - 5}, secret, algorithm="HS256"),
        "audience": jwt.encode({**claims, "aud": "x"}, secret, algorithm="HS256"),
        "issuer": jwt.encode({**claims, "iss": "x"}, secret, algorithm="HS256"),
        "alg_none": jwt.encode(claims, key="", algorithm="none"),
        "garbage": "x.y.z",
    }[kind]
    with pytest.raises(UnauthorizedError):
        decode_access_token(cfg, token)


def test_refresh_tokens_are_random_and_hashed(cfg: Settings) -> None:
    a, b = new_refresh_token(), new_refresh_token()
    assert a != b and len(a) >= 64
    digest = hash_refresh_token(cfg, a)
    assert digest != a and len(digest) == 64 and digest == hash_refresh_token(cfg, a)
    other = cfg.model_copy(update={"jwt_refresh_secret": SecretStr("c" * 40)})
    assert hash_refresh_token(other, a) != digest  # keyed: a DB leak alone cannot forge tokens


async def test_password_hashing_is_argon2id() -> None:
    h = await hash_password("S3cret!pass")
    assert h.startswith("$argon2id$")
    assert await verify_password(h, "S3cret!pass")
    assert not await verify_password(h, "wrong")
    assert not await verify_password("not-a-hash", "x")
    assert not needs_rehash(h)


def test_system_roles_reference_real_permissions() -> None:
    for role in SYSTEM_ROLES:
        assert set(role.permissions) <= set(PERMISSION_INDEX), role.key
    assert set(INSTITUTION_ADMIN.permissions) == set(PERMISSION_INDEX)
    assert FACULTY.assignable_scope == "assigned"  # never tenant-wide
    assert P.PEOPLE_USER_MANAGE not in FACULTY.permissions + STUDENT.permissions
    assert not {p for p in STUDENT.permissions if PERMISSION_INDEX[p].scoped}


def test_require_permission_rejects_unknown_keys() -> None:
    with pytest.raises(ValueError):
        require_permission("people.user.mange")  # typo must fail at import time


def _markers_in(dependant: object) -> list[str]:
    markers: list[str] = []
    call = getattr(dependant, "call", None)
    if call is not None and hasattr(call, AUTHZ_MARKER):
        markers.append(getattr(call, AUTHZ_MARKER))
    for sub in getattr(dependant, "dependencies", []):
        markers.extend(_markers_in(sub))
    return markers


def _iter_operations(routes: list[Any], prefix: str = "", inherited: tuple[Any, ...] = ()) -> Any:
    """Flatten routers. FastAPI >= 0.16x wraps included routers in ``_IncludedRouter``
    (``original_router`` + ``include_context``); the version is pinned by uv.lock."""
    for route in routes:
        if isinstance(route, APIRoute):
            yield prefix + route.path, route, inherited
        elif hasattr(route, "original_router"):
            ctx = route.include_context
            yield from _iter_operations(
                route.original_router.routes,
                prefix + ctx.prefix,
                inherited + tuple(ctx.dependencies),
            )


def undeclared_routes(app: FastAPI, prefix: str = "/api/v1") -> list[str]:
    bad = []
    for path, route, inherited in _iter_operations(list(app.router.routes)):
        if not path.startswith(prefix):
            continue
        markers = _markers_in(route.dependant)
        for dep in inherited:
            markers.extend(_markers_in(get_dependant(path=path, call=dep.dependency)))
        if len(markers) != 1:
            bad.append(f"{sorted(route.methods)} {path}: {markers}")
    return bad


def operation_paths(app: FastAPI) -> set[str]:
    return {path for path, _, _ in _iter_operations(list(app.router.routes))}


def test_every_api_route_declares_exactly_one_authorization_marker() -> None:
    app = create_app(
        Settings(  # type: ignore[call-arg]
            env="test",
            database_url="postgresql+asyncpg://u:p@h/db",
            redis_url="redis://h/0",
            jwt_access_secret="a" * 40,
            jwt_refresh_secret="b" * 40,
        )
    )
    assert undeclared_routes(app) == []
    paths = operation_paths(app)
    assert {"/api/v1/auth/login", "/api/v1/auth/me", "/api/v1/health"} <= paths


def test_coverage_check_detects_unprotected_routes() -> None:
    app = FastAPI()
    router = APIRouter(prefix="/api/v1")

    @router.get("/open-by-mistake")
    async def forgotten() -> dict[str, str]:
        return {}

    @router.get("/ok-public", dependencies=[Depends(public_endpoint)])
    async def ok_public() -> dict[str, str]:
        return {}

    @router.get("/ok-auth")
    async def ok_auth(_: object = Depends(require_authenticated)) -> dict[str, str]:
        return {}

    @router.get("/double", dependencies=[Depends(public_endpoint)])
    async def double(_: object = Depends(require_authenticated)) -> dict[str, str]:
        return {}

    app.include_router(router)
    flagged = undeclared_routes(app)
    assert len(flagged) == 2
    assert any("/open-by-mistake" in f for f in flagged) and any("/double" in f for f in flagged)
